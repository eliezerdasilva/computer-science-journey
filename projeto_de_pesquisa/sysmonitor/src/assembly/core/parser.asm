; ============================================================
; UTILITÁRIOS DE PARSING
; ------------------------------------------------------------
; Três funções usadas por todos os módulos:
;   sm_parse_u64   — converte decimal em inteiro
;   sm_copy_string — copia string com limite e NUL
;   sm_read_file   — lê arquivo inteiro em buffer
; ============================================================
global sm_parse_u64, sm_copy_string, sm_read_file
extern sm_sys_open, sm_sys_read, sm_sys_close

section .text

; ============================================================
; sm_parse_u64(rdi = string) -> rax = valor, rdx = cursor pós-número
; ------------------------------------------------------------
; CONTRATO INTERNO (não é ABI padrão!): retorna DOIS valores.
;   RAX = número convertido
;   RDX = ponteiro para o primeiro caractere APÓS o número
; Isso permite encadear chamadas:
;     mov rdi, rdx   ; próximo campo começa onde o anterior parou
; É o que permite percorrer uma linha com N campos numéricos
; (ex.: /proc/net/dev tem 16 campos por interface; /proc/<pid>/stat
; tem dezenas de campos).
; ============================================================
sm_parse_u64:
    xor eax, eax        ; RAX = 0 (acumulador). "xor" é mais rápido
                        ; que "mov eax,0" e não cria dependência.
    mov rdx, rdi        ; RDX = cursor. Usar RDX (e não um temporário)
                        ; é proposital: RDX é o "segundo retorno".

.skip:
    cmp byte [rdx], ' ' ; é espaço?
    je .inc
    cmp byte [rdx], 9   ; é TAB? (9 = '\t')
    jne .digits         ; não é espaço nem TAB → começa a ler
.inc:
    inc rdx
    jmp .skip           ; pula espaços/TABs iniciais. /proc usa
                        ; espaços múltiplos como separador
                        ; (ex.: "cpu  123 456 ...").

.digits:
    movzx ecx, byte [rdx] ; lê 1 byte e zera os bits altos de ECX.
                          ; "movzx" (zero-extend) evita lixo em CH,
                          ; importante porque comparamos CL depois.
    cmp cl, '0'           ; < '0' (0x30)? não é dígito
    jb .done              ; jb = jump if below (unsigned)
    cmp cl, '9'           ; > '9' (0x39)? não é dígito
    ja .done              ; ja = jump if above (unsigned)
    imul rax, rax, 10     ; RAX *= 10 — desloca a casa decimal.
                          ; imul de 3 operandos NÃO destrói RAX original.
    sub ecx, '0'          ; ASCII → valor: '5'(0x35) - '0'(0x30) = 5
    add rax, rcx          ; acumula o dígito
    inc rdx               ; avança o cursor
    jmp .digits           ; repete até achar não-dígito

.done:
    ret                   ; RAX = valor; RDX = cursor pós-número.
                          ; Se não havia dígito, RAX=0 e RDX = RDI inicial.
                          ; O chamador detecta isso com "cmp rdx, r12".

; ============================================================
; sm_copy_string(rdi = src, rsi = dst, rdx = max)
; ------------------------------------------------------------
; Copia no máximo "max" bytes de src para dst, parando em:
;   - NUL ('\0')
;   - newline ('\n')
;   - max bytes
; Sempre NUL-termina o destino. Retorna em RAX o número de
; bytes copiados (sem contar o '\0').
;
; Para em '\n' porque campos de /proc terminam em newline;
; parar em NUL evita ler além do buffer; parar em max evita
; overflow no destino.
; ============================================================
sm_copy_string:
    xor eax, eax            ; RAX = índice i = 0
.loop:
    cmp rax, rdx            ; i >= max? → termina
    jae .finish
    mov cl, [rdi+rax]       ; lê 1 byte da fonte
    test cl, cl             ; é NUL?
    jz .finish
    cmp cl, 10              ; é newline?
    je .finish
    mov [rsi+rax], cl       ; copia para o destino
    inc rax
    jmp .loop
.finish:
    mov byte [rsi+rax], 0   ; NUL-termina o destino na posição i.
                            ; Se i == max, escreve no byte "max",
                            ; que o chamador deve ter reservado.
    ret                     ; RAX = bytes copiados

; ============================================================
; sm_read_file(rdi = path, rsi = buffer, rdx = capacity)
; -> RAX = bytes lidos ou -errno
; ------------------------------------------------------------
; Abre o arquivo, lê até "capacity-1" bytes, fecha e
; NUL-termina o buffer. O "-1" reserva espaço para o '\0'.
; Se a leitura falhar, propaga -errno de read (ou de open).
; ============================================================
sm_read_file:
    push rbx                ; preserva callee-saved
    push r12
    push r13
    mov r12, rdi            ; R12 = path
    mov r13, rsi            ; R13 = buffer
    mov rbx, rdx            ; RBX = capacidade

    mov rdi, r12            ; RDI = path (1º arg de open)
    xor esi, esi            ; RSI = 0 (O_RDONLY)
    xor edx, edx            ; RDX = 0 (mode, ignorado sem O_CREAT)
    call sm_sys_open
    test rax, rax           ; RAX < 0? (fd negativo = erro)
    js .out                 ; sim → retorna erro
    mov r12, rax            ; R12 = fd (substitui o path, que não
                            ; é mais necessário)

    mov rdi, rax            ; RDI = fd
    mov rsi, r13            ; RSI = buffer
    lea rdx, [rbx-1]        ; RDX = capacidade-1 (reserva 1 byte
                            ; para o '\0'). "lea" faz aritmética
                            ; sem acessar memória.
    call sm_sys_read
    mov rbx, rax            ; RBX = bytes lidos (ou -errno)

    mov rdi, r12            ; RDI = fd
    call sm_sys_close       ; fecha o arquivo (ignora erro de close;
                            ; não há muito a fazer se falhar)

    test rbx, rbx           ; read falhou?
    js .readerr
    mov byte [r13+rbx], 0   ; NUL-termina o buffer na posição lida
    mov rax, rbx            ; RAX = bytes lidos
    jmp .out
.readerr:
    mov rax, rbx            ; propaga -errno de read
.out:
    pop r13
    pop r12
    pop rbx
    ret