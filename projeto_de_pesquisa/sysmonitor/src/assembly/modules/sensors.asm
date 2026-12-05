; ============================================================
; sm_read_sensors(rdi = SmLists*)
; ------------------------------------------------------------
; Lê thermal_zone0 e grava no PRIMEIRO slot de sensors.
;
; Layout de SmLists (ver storage.asm):
;   sensors[0] @ 10256 (16 + 128*80)
; SmSensor: label[96]@0, milli_celsius@96. Stride = 104.
;
; Se o arquivo não existir (máquina sem sensor), grava
; sensor_count = 0 e retorna SUCESSO (0) — não é erro fatal,
; é apenas ausência de hardware.
; ============================================================
extern sm_read_file, sm_parse_u64
global sm_read_sensors

section .rodata
sensor_path:  db '/sys/class/thermal/thermal_zone0/temp', 0
sensor_label: db 'thermal_zone0', 0

section .bss
sensor_buf: resb 64           ; valor em milésimos de °C, ex.: "45000\n"

section .text
sm_read_sensors:
    push rbx
    mov rbx, rdi              ; RBX = base de SmLists

    lea rdi, [rel sensor_path] ; RDI = caminho do sensor
    lea rsi, [rel sensor_buf]  ; RSI = buffer
    mov edx, 64                ; RDX = capacidade
    call sm_read_file
    test rax, rax
    js .none                   ; não existe → sensor_count = 0

    lea rdi, [rel sensor_buf]
    call sm_parse_u64          ; converte milésimos de °C
    mov r8, rax                ; R8 = temperatura

    ; sensors[0] fica em lists + 16 + 10240 = lists + 10256
    lea rdx, [rbx+16+10240]    ; RDX = &sensors[0].label
    lea rsi, [rel sensor_label] ; RSI = "thermal_zone0"
    mov ecx, 13                ; comprimento (sem '\0')
.copy:
    mov al, [rsi]              ; lê 1 byte da string constante
    mov [rdx], al              ; copia para a struct
    inc rsi
    inc rdx
    test al, al                ; copiou o '\0'?
    jz .temp                   ; sim → termina
    dec ecx
    jnz .copy                  ; repete enquanto ECX > 0

.temp:
    mov [rbx+16+10240+96], r8  ; sensors[0].milli_celsius (offset 96)
    mov dword [rbx+4], 1       ; sensor_count = 1
    xor eax, eax               ; sucesso
    jmp .done

.none:
    mov dword [rbx+4], 0       ; sensor_count = 0
    xor eax, eax               ; retorna sucesso mesmo sem sensor
.done:
    pop rbx
    ret