; ============================================================
; Programa: imprime "Salve, simpatia!" e encerra
; Arquitetura: x86-64 / Linux (NASM)
; ============================================================

section .rodata                 ; seção de dados somente leitura (constantes)
    msg db "Salve, simpatia!", 10   ; string + byte 10 (\n, nova linha)
    len equ $ - msg                 ; len = tamanho da string em bytes

section .text                   ; seção de código executável
    global _start               ; expõe _start ao linker (ponto de entrada)

_start:                         ; início da execução do programa
    mov rax, 1                  ; rax = 1  -> número da syscall write
    mov rdi, 1                  ; rdi = 1  -> fd 1 (stdout)
    mov rsi, msg                ; rsi     -> ponteiro para a string
    mov rdx, len                ; rdx     -> quantidade de bytes a escrever
    syscall                     ; executa write(1, msg, len)

    mov rax, 60                 ; rax = 60 -> número da syscall exit
    mov rdi, 0                  ; rdi = 0  -> código de saída (sucesso)
    syscall                     ; executa exit(0)