; ============================================================
; WRAPPERS DE SYSCALL — Linux x86-64
; ------------------------------------------------------------
; A ABI de função (System V AMD64) e a ABI de syscall Linux
; coincidem nos três primeiros argumentos:
;     função: RDI, RSI, RDX, RCX, R8, R9   (retorno em RAX)
;     syscall: RDI, RSI, RDX, R10, R8, R9  (número em RAX)
; Por isso o wrapper só precisa carregar o NÚMERO da syscall
; em RAX e executar "syscall". O kernel destrói RCX e R11 —
; por isso não os usamos depois do "syscall".
;
; Retorno em RAX:
;     >= 0  sucesso (fd, bytes lidos, 0, etc.)
;     <  0  -errno (ex.: -2 = ENOENT, -13 = EACCES)
;
; Não há prólogo/epílogo porque nenhum callee-saved é tocado
; (RBX, RBP, R12–R15). São funções "folha".
; ============================================================

; Números das syscalls no Linux x86-64 (tabela oficial do kernel)
%define SYS_READ       0
%define SYS_WRITE      1
%define SYS_OPEN       2
%define SYS_CLOSE      3
%define SYS_NANOSLEEP  35
%define SYS_KILL       62
%define SYS_GETDENTS64 217
%define SYS_STATFS     137
%define SYS_EXIT       60

global sm_sys_read, sm_sys_open, sm_sys_close
global sm_sys_getdents64, sm_sys_statfs, sm_sys_kill

section .text

; ------------------------------------------------------------
; sm_sys_read(fd, buf, count) -> bytes lidos ou -errno
; ------------------------------------------------------------
sm_sys_read:
    mov eax, SYS_READ   ; número da syscall read (0) em RAX.
                        ; EAX (32 bits) basta e zera a parte alta.
    syscall             ; entra no kernel. RDI=fd, RSI=buf, RDX=count
                        ; já vieram do chamador (coincidência de ABI).
                        ; O kernel destrói RCX e R11.
    ret                 ; RAX = bytes lidos ou -errno.

; ------------------------------------------------------------
; sm_sys_open(path, flags, mode) -> fd ou -errno
; ------------------------------------------------------------
sm_sys_open:
    mov eax, SYS_OPEN   ; syscall open (2): RDI=path, RSI=flags, RDX=mode.
                        ; "open" é legado (o moderno é "openat"), mas
                        ; funciona em x86-64 para caminhos absolutos.
    syscall
    ret                 ; RAX = fd ou -errno.

; ------------------------------------------------------------
; sm_sys_close(fd) -> 0 ou -errno
; ------------------------------------------------------------
sm_sys_close:
    mov eax, SYS_CLOSE  ; syscall close (3): RDI=fd.
    syscall
    ret

; ------------------------------------------------------------
; sm_sys_getdents64(fd, buf, len) -> bytes escritos ou -errno
; ------------------------------------------------------------
sm_sys_getdents64:
    mov eax, SYS_GETDENTS64 ; syscall 217: RDI=fd, RSI=buf, RDX=len.
                            ; Preenche buf com struct linux_dirent64:
                            ;   d_ino@0(8) d_off@8(8) d_reclen@16(2)
                            ;   d_type@18(1) d_name@19(...)
                            ; d_reclen é o tamanho da entrada (para
                            ; avançar para a próxima).
    syscall
    ret                     ; RAX = bytes escritos ou -errno.

; ------------------------------------------------------------
; sm_sys_statfs(path, buf) -> 0 ou -errno
; ------------------------------------------------------------
sm_sys_statfs:
    mov eax, SYS_STATFS ; syscall 137: RDI=path, RSI=struct statfs*.
                        ; Layout x86-64: f_bsize@8, f_blocks@16,
                        ; f_bfree@24, f_bavail@32.
    syscall
    ret

; ------------------------------------------------------------
; sm_sys_kill(pid, sig) -> 0 ou -errno
; ------------------------------------------------------------
sm_sys_kill:
    mov eax, SYS_KILL   ; syscall 62: RDI=pid, RSI=signal.
    syscall
    ret