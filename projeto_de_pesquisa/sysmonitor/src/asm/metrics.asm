; Numeric parsing and metric calculations used by the C/GTK frontend.
BITS 64
default rel
global sm_parse_u64
global sm_percent_u64
global sm_cpu_percent
global sm_rate_kbps
section .text
; uint64_t sm_parse_u64(const char *text, const char **endptr)
; Skips spaces/tabs, parses decimal digits. RDI=text, RSI=endptr.
sm_parse_u64:
    push rbx
    mov rbx, rdi
.skip:
    movzx eax, byte [rbx]
    cmp al, ' '
    je .advance
    cmp al, 9
    je .advance
    jmp .digits
.advance:
    inc rbx
    jmp .skip
.digits:
    xor r8d, r8d
.loop:
    movzx eax, byte [rbx]
    cmp al, '0'
    jb .finish
    cmp al, '9'
    ja .finish
    imul r8, r8, 10
    sub eax, '0'
    add r8, rax
    inc rbx
    jmp .loop
.finish:
    test rsi, rsi
    jz .return
    mov [rsi], rbx
.return:
    mov rax, r8
    pop rbx
    ret

; uint64_t sm_percent_u64(uint64_t part, uint64_t total)
; Integer percentage, 0 when total=0.
sm_percent_u64:
    test rsi, rsi
    jz .zero
    mov rax, rdi
    imul rax, rax, 100
    xor edx, edx
    div rsi
    ret
.zero:
    xor eax, eax
    ret

; double sm_cpu_percent(uint64_t total_delta, uint64_t idle_delta)
; Returns (total-idle)*100/total as IEEE-754 double.
sm_cpu_percent:
    test rdi, rdi
    jz .cpu_zero
    mov r8, rdi                    ; total delta
    sub rdi, rsi                   ; busy delta = total - idle
    cvtsi2sd xmm0, rdi
    mov eax, 100
    cvtsi2sd xmm1, rax
    mulsd xmm0, xmm1
    cvtsi2sd xmm1, r8
    divsd xmm0, xmm1
    ret
.cpu_zero:
    xorpd xmm0, xmm0
    ret

; double sm_rate_kbps(uint64_t byte_delta, uint64_t elapsed_ms)
; KB/s = bytes * 1000 / elapsed_ms / 1024
sm_rate_kbps:
    test rsi, rsi
    jz .rate_zero
    cvtsi2sd xmm0, rdi
    mov eax, 1000
    cvtsi2sd xmm1, rax
    mulsd xmm0, xmm1
    cvtsi2sd xmm1, rsi
    divsd xmm0, xmm1
    mov eax, 1024
    cvtsi2sd xmm1, rax
    divsd xmm0, xmm1
    ret
.rate_zero:
    xorpd xmm0, xmm0
    ret
