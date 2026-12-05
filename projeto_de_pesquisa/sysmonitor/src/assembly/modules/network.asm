; ============================================================
; sm_read_network(rdi = SmNetworkInfo*)
; ------------------------------------------------------------
; Lê /proc/net/dev e soma RX/TX de todas as interfaces,
; ignorando loopback (lo). Calcula delta contra a chamada
; anterior (prev_rx/prev_tx no .bss).
;
; SmNetworkInfo: rx@0, tx@8, rx_delta@16, tx_delta@24.
;
; Formato de /proc/net/dev (após o cabeçalho de 2 linhas):
;   iface: rx_bytes rx_packets rx_errs rx_drop rx_fifo rx_frame
;          rx_compressed rx_multicast tx_bytes tx_packets ...
; Ou seja: 8 campos de RX, depois 8 de TX (por interface).
; ============================================================
extern sm_read_file, sm_parse_u64
global sm_read_network

section .rodata
path: db '/proc/net/dev', 0

section .bss
buf: resb 8192
prev_rx:    resq 1           ; RX da chamada anterior
prev_tx:    resq 1           ; TX da chamada anterior
prev_valid: resq 1           ; 1 se prev_* já foi preenchido

section .text
sm_read_network:
    push rbx
    push r12
    push r13
    mov rbx, rdi              ; RBX = ponteiro de SmNetworkInfo

    lea rdi, [rel path]
    lea rsi, [rel buf]
    mov edx, 8192
    call sm_read_file
    test rax, rax
    js .done                  ; falhou → retorna -errno

    lea r12, [rel buf]        ; R12 = cursor de linha
    xor r8d, r8d              ; R8 = soma RX (zera via R8D)
    xor r9d, r9d              ; R9 = soma TX

.line:
    cmp byte [r12], 0         ; fim do buffer?
    je .finish

    mov r10, r12              ; R10 = cursor para achar ':'
.colon:
    cmp byte [r10], ':'       ; achou ':'?
    je .gotcolon
    cmp byte [r10], 10        ; fim de linha sem ':'? (cabeçalho)
    je .nextline
    cmp byte [r10], 0         ; fim do buffer?
    je .finish
    inc r10
    jmp .colon

.gotcolon:
    cmp byte [r12], ' '       ; linha começa com espaço? ("  lo:")
    jne .parse
    cmp byte [r10-2], 'l'     ; dois chars antes do ':' são "lo"?
    jne .parse
    cmp byte [r10-1], 'o'
    je .nextline              ; é loopback → pula

.parse:
    lea rdi, [r10+1]          ; RDI = primeiro campo após ':'
    call sm_parse_u64         ; lê RX bytes
    add r8, rax               ; acumula

    mov rdi, rdx              ; avança para o próximo campo
    mov r11d, 7               ; 7 campos a pular
.skip:
    call sm_parse_u64
    mov rdi, rdx
    dec r11d
    jnz .skip

    call sm_parse_u64         ; próximo campo = TX bytes
    add r9, rax               ; acumula

.nextline:
    mov r12, r10
.scanend:
    cmp byte [r12], 10        ; avança até '\n'
    je .afterline
    cmp byte [r12], 0
    je .finish
    inc r12
    jmp .scanend
.afterline:
    inc r12                   ; pula '\n'
    jmp .line

.finish:
    mov [rbx], r8             ; rx_bytes (offset 0)
    mov [rbx+8], r9           ; tx_bytes (offset 8)

    cmp qword [rel prev_valid], 0
    je .first                 ; primeira chamada → delta 0
    mov rax, r8
    sub rax, [rel prev_rx]    ; delta_rx = atual - anterior
    mov [rbx+16], rax         ; rx_delta_bytes (offset 16)
    mov rax, r9
    sub rax, [rel prev_tx]
    mov [rbx+24], rax         ; tx_delta_bytes (offset 24)
    jmp .save

.first:
    mov qword [rbx+16], 0     ; primeira vez → delta 0
    mov qword [rbx+24], 0

.save:
    mov [rel prev_rx], r8     ; atualiza "anterior"
    mov [rel prev_tx], r9
    mov qword [rel prev_valid], 1
    xor eax, eax              ; sucesso
.done:
    pop r13
    pop r12
    pop rbx
    ret