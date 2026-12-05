; ============================================================
; sm_read_memory(rdi = SmMemoryInfo*)
; ------------------------------------------------------------
; Lê /proc/meminfo e extrai MemTotal, MemAvailable, SwapTotal
; e SwapFree (todos em KB). Calcula used = total - available.
;
; SmMemoryInfo: total@0, available@8, used@16, swap_total@24,
;               swap_free@32.
;
; /proc/meminfo tem o formato:
;   MemTotal:       16384000 kB
;   MemAvailable:   12000000 kB
;   ...
; get_value busca a chave no buffer e chama sm_parse_u64 no
; número seguinte.
; ============================================================
%define MEM_TOTAL 0
%define MEM_AVAILABLE 8
%define MEM_USED 16
%define SWAP_TOTAL 24
%define SWAP_FREE 32

extern sm_read_file, sm_parse_u64
global sm_read_memory

section .rodata
p_mem:       db '/proc/meminfo', 0
k_total:     db 'MemTotal:', 0
k_avail:     db 'MemAvailable:', 0
k_swap:      db 'SwapTotal:', 0
k_swapfree:  db 'SwapFree:', 0

section .bss
mem_buf: resb 8192

section .text
; ============================================================
; get_value(rdi = chave, rsi = comprimento) -> rax = valor ou 0
; ------------------------------------------------------------
; Varre mem_buf linha a linha comparando os primeiros
; "comprimento" chars com a chave. Se achar, converte o número
; seguinte. Se não achar, retorna 0.
; ============================================================
get_value:
    push r11                  ; preserva R11 (usado como temporário)
    mov r11, rdi              ; R11 = chave
    mov r10, rsi              ; R10 = comprimento da chave
    lea r8, [rel mem_buf]     ; R8 = cursor no buffer

.scan:
    cmp byte [r8], 0          ; fim do buffer?
    je .missing
    mov r9, r8                ; R9 = início da linha candidata
    xor ecx, ecx              ; ECX = índice de comparação

.match:
    cmp rcx, r10              ; comparou todos os chars?
    je .found                 ; sim → achou
    mov al, [r9+rcx]          ; AL = char do buffer
    cmp al, [r11+rcx]         ; compara com char da chave
    jne .next                 ; diferente → próxima linha
    inc rcx
    jmp .match

.next:
    cmp byte [r8], 10         ; fim de linha?
    je .newline
    cmp byte [r8], 0          ; fim do buffer?
    je .missing
    inc r8                    ; avança
    jmp .next
.newline:
    inc r8                    ; pula '\n' e tenta próxima linha
    jmp .scan

.found:
    lea rdi, [r9+r10]         ; RDI = posição após a chave
    call sm_parse_u64         ; converte o número seguinte
    pop r11
    ret                       ; RAX = valor

.missing:
    xor eax, eax              ; não achou → 0
    pop r11
    ret

; ============================================================
; sm_read_memory — função principal
; ============================================================
sm_read_memory:
    push rbx
    mov rbx, rdi              ; RBX = ponteiro de SmMemoryInfo

    lea rdi, [rel p_mem]
    lea rsi, [rel mem_buf]
    mov edx, 8192
    call sm_read_file
    test rax, rax
    js .err                   ; falhou → retorna -errno

    lea rdi, [rel k_total]
    mov esi, 9                ; "MemTotal:" tem 9 chars
    call get_value
    mov [rbx+MEM_TOTAL], rax  ; offset 0

    lea rdi, [rel k_avail]
    mov esi, 13               ; "MemAvailable:" tem 13
    call get_value
    mov [rbx+MEM_AVAILABLE], rax ; offset 8

    mov rdx, [rbx+MEM_TOTAL]
    sub rdx, rax              ; used = total - available
    mov [rbx+MEM_USED], rdx   ; offset 16

    lea rdi, [rel k_swap]
    mov esi, 10               ; "SwapTotal:" tem 10
    call get_value
    mov [rbx+SWAP_TOTAL], rax ; offset 24

    lea rdi, [rel k_swapfree]
    mov esi, 9                ; "SwapFree:" tem 9
    call get_value
    mov [rbx+SWAP_FREE], rax  ; offset 32

    xor eax, eax              ; sucesso
    jmp .done
.err:
    ; RAX já contém -errno vindo de sm_read_file
.done:
    pop rbx
    ret