; ============================================================
; sm_read_storage(rdi = SmLists*)
; ------------------------------------------------------------
; Consulta statfs("/") e preenche o PRIMEIRO slot de storage.
; Offsets hardcoded (documentados abaixo) porque SmLists é grande
; e o assembly precisa saber exatamente onde fica storage[0].
;
; Layout de SmLists:
;   process_count   @ 0
;   sensor_count    @ 4
;   storage_count   @ 8
;   reserved        @ 12
;   processes[128]  @ 16        (stride 80  → 128*80 = 10240)
;   sensors[16]     @ 10256     (stride 104 → 16*104 = 1664)
;   storage[8]      @ 11920     (stride 120)
;
; SmStorageInfo: total_bytes@0, available_bytes@8, used_bytes@16,
;                mountpoint[96]@24. Stride = 120.
; ============================================================
extern sm_sys_statfs
global sm_read_storage

section .rodata
root_path: db '/', 0          ; partição raiz

section .bss
statfs_buf: resb 128          ; struct statfs (x86-64 tem ~120 bytes)

section .text
sm_read_storage:
    push rbx
    mov rbx, rdi              ; RBX = base de SmLists

    lea rdi, [rel root_path]  ; RDI = "/" (1º arg de statfs)
    lea rsi, [rel statfs_buf] ; RSI = buffer de saída (2º arg)
    call sm_sys_statfs        ; preenche statfs_buf; RAX = 0 ou -errno
    test rax, rax
    js .err                   ; falhou → retorna -1

    ; statfs x86-64: f_bsize@8, f_blocks@16, f_bavail@32
    ; total = f_bsize * f_blocks
    mov rax, [rel statfs_buf+8]   ; f_bsize (tamanho do bloco)
    imul rax, [rel statfs_buf+16] ; × f_blocks → total em bytes
    mov [rbx+11920], rax          ; storage[0].total_bytes

    ; available = f_bsize * f_bavail (disponível p/ não-root)
    mov rax, [rel statfs_buf+8]
    imul rax, [rel statfs_buf+32] ; × f_bavail
    mov [rbx+11928], rax          ; storage[0].available_bytes

    ; used = total - available
    mov rdx, [rbx+11920]
    sub rdx, [rbx+11928]
    mov [rbx+11936], rdx          ; storage[0].used_bytes

    ; mountpoint = "/"
    mov byte [rbx+11944], '/'     ; mountpoint[0]
    mov byte [rbx+11945], 0       ; mountpoint[1] = '\0'

    mov dword [rbx+8], 1          ; storage_count = 1
    xor eax, eax                  ; sucesso
    jmp .done

.err:
    mov rax, -1                   ; erro genérico
.done:
    pop rbx
    ret