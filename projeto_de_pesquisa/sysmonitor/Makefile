NASM      := nasm
CC        := gcc
BUILD     := build
ASM_DIR   := src/asm
C_DIR     := src/c
INCLUDE   := include
GTK_CFLAGS := $(shell pkg-config --cflags gtk4 2>/dev/null)
GTK_LIBS   := $(shell pkg-config --libs gtk4 2>/dev/null)
CFLAGS    := -Wall -Wextra -Wpedantic -O2 -g -I$(INCLUDE) $(GTK_CFLAGS)
ASMFLAGS  := -f elf64 -g -F dwarf

ASM_OBJS := $(BUILD)/syscalls.o $(BUILD)/metrics.o
C_OBJS   := $(BUILD)/collector.o $(BUILD)/main.o

.PHONY: all clean check-deps run debug test
all: check-deps $(BUILD)/sysmonitor

check-deps:
	@command -v $(NASM) >/dev/null || (echo "Erro: NASM não encontrado. Instale nasm."; exit 1)
	@command -v $(CC) >/dev/null || (echo "Erro: GCC não encontrado."; exit 1)
	@pkg-config --exists gtk4 || (echo "Erro: GTK 4 development files não encontrados. Instale libgtk-4-dev."; exit 1)

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/syscalls.o: $(ASM_DIR)/syscalls.asm | $(BUILD)
	$(NASM) $(ASMFLAGS) $< -o $@

$(BUILD)/metrics.o: $(ASM_DIR)/metrics.asm | $(BUILD)
	$(NASM) $(ASMFLAGS) $< -o $@

$(BUILD)/collector.o: $(C_DIR)/collector.c $(INCLUDE)/sysmonitor.h | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/main.o: $(C_DIR)/main.c $(INCLUDE)/sysmonitor.h | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/sysmonitor: $(ASM_OBJS) $(C_OBJS)
	$(CC) -o $@ $^ $(GTK_LIBS) -lm -no-pie

run: all
	./$(BUILD)/sysmonitor

debug: all
	gdb ./$(BUILD)/sysmonitor

$(BUILD)/metrics_test: tests/metrics_test.c $(ASM_OBJS) $(INCLUDE)/sysmonitor.h
	$(CC) -Wall -Wextra -I$(INCLUDE) -o $@ tests/metrics_test.c $(ASM_OBJS) -no-pie -lm

test: $(BUILD)/metrics_test
	./$(BUILD)/metrics_test

clean:
	rm -rf $(BUILD)
