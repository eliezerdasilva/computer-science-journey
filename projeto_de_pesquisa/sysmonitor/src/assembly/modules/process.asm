; ============================================================
; sm_read_processes(rdi = SmLists*)
; ------------------------------------------------------------
; Enumera /proc com getdents64, e para cada entrada cujo nome
; começa com dígito (PID), lê /proc/<pid>/stat e extrai:
;   - nome do comando (entre parênteses)
;   - estado (1 char após ") ")
;   - RSS (21º campo numérico após o estado)
;
; SmProcess stride 80: pid@0, name@4, state@68, rss_kb@72.
; processes[0] fica em lists + 16.
;
; getdents64 devolve struct linux_dirent64:
;   d_ino@0(8) d_off@8(8) d_reclen@16(2) d_type@18(1) d_name@19
; ============================================================
extern sm_sys_open, sm_sys_close, sm_sys_getdents64, sm_read_file, sm_parse_u64, sm_sys_kill
global sm_read_processes, sm_send_signal

section .rodata
procdir: db '/proc', 0

section .bss
dirbuf:  resb 32768          ; lote de getdents64 (32 KB)
statbuf: resb 4096           ; conteúdo de /proc/<pid>/stat
pathbuf: resb 64             ; "/proc/<pid>/stat"
pidtmp:  resb 24             ; buffer temporário p/ dígitos do PID

section .text
sm_read_processes:
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov rbx, rdi              ; RBX = base de SmLists
    mov dword [rbx], 0        ; process_count = 0

    lea rdi, [rel procdir]    ; "/proc"
    xor esi, esi              ; O_RDONLY
    xor edx, edx              ; mode (ignorado sem O_CREAT)
    call sm_sys_open
    test rax, rax
    js .error                 ; falhou → -1
    mov r12, rax              ; R12 = fd do diretório

.read_batch:
    mov rdi, r12              ; RDI = fd
    lea rsi, [rel dirbuf]     ; RSI = buffer
    mov edx, 32768            ; RDX = capacidade
    call sm_sys_getdents64    ; preenche dirbuf; RAX = bytes ou -errno
    test rax, rax
    jle .close                ; 0 = fim; <0 = erro
    lea r13, [rel dirbuf]     ; R13 = entrada atual
    lea r14, [r13+rax]        ; R14 = fim do lote

.next_entry:
    cmp r13, r14              ; acabou o lote?
    jae .read_batch           ; sim → lê próximo lote
    movzx ecx, word [r13+16]  ; ECX = d_reclen (tamanho da entrada)
    test ecx, ecx
    jz .close                 ; d_reclen 0 = fim
    lea rdi, [r13+19]         ; RDI = d_name (offset 19)
    movzx eax, byte [rdi]
    cmp al, '0'               ; nome começa com dígito?
    jb .advance               ; não → pula (., .., etc.)
    cmp al, '9'
    ja .advance
    call sm_parse_u64         ; converte PID
    cmp byte [rdx], 0         ; consumiu o nome inteiro? (termina em '\0')
    jne .advance              ; não (ex.: "123abc") → pula
    mov r15, rax              ; R15 = PID
    cmp dword [rbx], 128      ; já temos 128 processos?
    jae .advance              ; sim → pula (limite SM_MAX_PROCESSES)

    ; ---- Monta "/proc/<pid>/stat" ----
    lea rdi, [rel pathbuf]
    mov byte [rdi], '/'       ; escreve "/proc/" byte a byte
    mov byte [rdi+1], 'p'
    mov byte [rdi+2], 'r'
    mov byte [rdi+3], 'o'
    mov byte [rdi+4], 'c'
    mov byte [rdi+5], '/'

    ; Converte PID para string decimal de trás para frente
    lea rdi, [rel pidtmp+23]  ; começa do fim do buffer
    mov byte [rdi], 0         ; NUL terminador
    mov rax, r15              ; RAX = PID
    mov r10, 10               ; divisor = 10
.pid_digits:
    xor edx, edx              ; limpa RDX para div (RDX:RAX / R10)
    div r10                   ; RAX = PID/10; RDX = PID%10
    add dl, '0'               ; dígito → ASCII
    dec rdi                   ; anda para trás
    mov [rdi], dl             ; grava o dígito
    test rax, rax
    jnz .pid_digits           ; repete enquanto quociente > 0

    ; Copia dígitos para pathbuf+6
    lea rsi, [rel pidtmp+23]
    mov rdx, rsi              ; RDX = fim
    mov rsi, rdi              ; RSI = início dos dígitos
    sub rdx, rsi              ; RDX = quantidade de dígitos
    mov rcx, rdx              ; RCX = contador p/ rep movsb
    lea rdi, [rel pathbuf+6]
    rep movsb                 ; copia RCX bytes de [RSI] para [RDI]

    ; Concatena "/stat\0"
    mov byte [rdi], '/'
    mov byte [rdi+1], 's'
    mov byte [rdi+2], 't'
    mov byte [rdi+3], 'a'
    mov byte [rdi+4], 't'
    mov byte [rdi+5], 0

    ; ---- Lê o arquivo stat ----
    lea rdi, [rel pathbuf]
    lea rsi, [rel statbuf]
    mov edx, 4096
    call sm_read_file
    test rax, rax
    js .advance               ; processo morreu entre getdents e read → pula

    ; ---- Localiza o nome entre "(" e ") " ----
    lea rsi, [rel statbuf]
.find_lparen:
    cmp byte [rsi], '('
    je .name_start
    cmp byte [rsi], 0
    je .advance
    inc rsi
    jmp .find_lparen
.name_start:
    inc rsi                   ; RSI = início do nome
    mov rdi, rsi
.find_rparen:
    cmp byte [rdi], ')'       ; procura ")"
    jne .check_end
    cmp byte [rdi+1], ' '     ; seguido de espaço?
    je .name_end
.check_end:
    cmp byte [rdi], 0
    je .advance
    inc rdi
    jmp .find_rparen

.name_end:
    mov r9, rdi               ; R9 = ponteiro para ')'
    mov eax, [rbx]            ; EAX = process_count
    imul rax, rax, 80         ; offset = count * 80 (stride)
    lea r10, [rbx+16+rax]     ; R10 = &processes[count]
    mov [r10], r15d           ; grava PID (offset 0)

    ; Copia nome (máx. 63 chars + '\0')
    mov rcx, r9
    sub rcx, rsi              ; RCX = tamanho do nome
    cmp rcx, 63
    jbe .copy_name
    mov ecx, 63               ; trunca
.copy_name:
    lea rdi, [r10+4]          ; destino = &name (offset 4)
    rep movsb                 ; copia RCX bytes
    mov byte [rdi], 0         ; NUL-termina

    ; Estado: 2 bytes após ')'
    mov al, [r9+2]
    mov [r10+68], al          ; state (offset 68)

    ; ---- Parseia 21 campos numéricos após o estado ----
    ; O 21º é RSS. Ordem em /proc/<pid>/stat (após o nome):
    ;   state ppid pgrp session tty_nr tpgid flags minflt cminflt
    ;   majflt cmajflt utime stime cutime cstime priority nice
    ;   num_threads itrealvalue starttime vsize rss ...
    ; Então RSS é o 22º campo total, mas o estado já foi lido,
    ; então contamos 21 a partir de r9+4.
    lea rsi, [r9+4]
    mov r11d, 21
.parse_fields:
    mov rdi, rsi
    call sm_parse_u64         ; lê um campo; RDX = próximo
    mov rsi, rdx
    dec r11d
    jnz .parse_fields

    ; RSS vem em páginas; converte para KiB (página = 4 KiB)
    shl rax, 2                ; RAX *= 4
    mov [r10+72], rax         ; rss_kb (offset 72)
    inc dword [rbx]           ; process_count++

.advance:
    movzx ecx, word [r13+16]  ; ECX = d_reclen
    add r13, rcx              ; avança para a próxima entrada
    jmp .next_entry

.close:
    mov rdi, r12
    call sm_sys_close         ; fecha o fd de /proc
    xor eax, eax              ; sucesso
    jmp .done
.error:
    mov rax, -1
.done:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

; ============================================================
; sm_send_signal(rdi = pid, rsi = signal)
; ------------------------------------------------------------
; Tail call para sm_sys_kill. Não precisa de prólogo porque
; os argumentos já estão em RDI/RSI e o "ret" de sm_sys_kill
; retorna direto para o chamador original.
; ============================================================
sm_send_signal:
    jmp sm_sys_kill