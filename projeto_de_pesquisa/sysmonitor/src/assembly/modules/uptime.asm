; ============================================================
; sm_read_uptime(rdi = SmUptimeInfo*)
; ------------------------------------------------------------
; Lê /proc/uptime, converte o primeiro número (segundos) e grava
; em uptime_seconds (offset 0). Retorna 0 em sucesso, -errno se
; a leitura falhar. É o módulo mais simples do projeto.
; ============================================================
extern sm_read_file, sm_parse_u64
global sm_read_uptime

section .rodata
path: db '/proc/uptime', 0   ; caminho do pseudoarquivo

section .bss
buf: resb 128                ; 128 bytes bastam: "12345.67 67890.12\n"

section .text
sm_read_uptime:
    push rbx                 ; preserva callee-saved (ABI SysV)
    mov rbx, rdi             ; RBX = ponteiro da struct (âncora)

    lea rdi, [rel path]      ; RDI = caminho (1º arg de sm_read_file)
    lea rsi, [rel buf]       ; RSI = buffer (2º arg)
    mov edx, 128             ; RDX = capacidade (3º arg)
    call sm_read_file        ; lê o arquivo inteiro; RAX = bytes ou -errno
    test rax, rax            ; RAX negativo?
    js .done                 ; sim → erro, retorna sem escrever na struct

    lea rdi, [rel buf]       ; RDI = início do buffer
    call sm_parse_u64        ; converte o primeiro número decimal
                             ; RAX = segundos; RDX = cursor pós-número
    mov [rbx], rax           ; uptime_seconds (offset 0 da struct)
    xor eax, eax             ; RAX = 0 (sucesso)
.done:
    pop rbx                  ; restaura callee-saved
    ret                      ; retorna ao C