; SysMonitor - Linux x86-64 raw syscalls (NASM)
; System V AMD64 ABI: RDI, RSI, RDX, RCX, R8, R9
; long sm_read_file(const char *path, char *buffer, size_t capacity)
; Returns bytes read or negative errno. Reads at most capacity-1 and NUL terminates.
BITS 64
default rel
global sm_read_file
section .text
sm_read_file:
    push r12
    push r13
    push r14
    mov r12, rsi                ; buffer
    mov r13, rdx                ; capacity
    mov r14, rdi                ; path
    test r13, r13
    jz .invalid
    ; openat(AT_FDCWD, path, O_RDONLY, 0)
    mov eax, 257                ; __NR_openat
    mov rdi, -100               ; AT_FDCWD
    mov rsi, r14
    xor edx, edx                ; O_RDONLY
    xor r10d, r10d
    syscall
    test rax, rax
    js .done
    mov r14, rax                ; fd
    ; read(fd, buffer, capacity-1)
    mov eax, 0                  ; __NR_read
    mov rdi, r14
    mov rsi, r12
    lea rdx, [r13-1]
    syscall
    mov r13, rax                ; preserve read result
    ; close(fd)
    mov eax, 3                  ; __NR_close
    mov rdi, r14
    syscall
    test r13, r13
    js .read_error
    mov byte [r12+r13], 0
    mov rax, r13
    jmp .done
.read_error:
    mov rax, r13
    jmp .done
.invalid:
    mov rax, -22                ; -EINVAL
.done:
    pop r14
    pop r13
    pop r12
    ret
