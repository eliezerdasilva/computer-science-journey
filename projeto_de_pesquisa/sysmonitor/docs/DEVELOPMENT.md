# Guia de desenvolvimento

## Ambiente Debian

```bash
sudo apt update
sudo apt install build-essential nasm binutils make pkg-config libgtk-4-dev gdb strace
```

## Compilação

```bash
make clean
make
```

O Makefile monta os `.asm` em ELF64, compila os arquivos C com as flags GTK 4 obtidas por `pkg-config` e faz a ligação final.

## Depuração

```bash
gdb ./build/sysmonitor
```

Pontos de parada úteis:

```gdb
break sm_read_file
break sm_parse_u64
break sm_collect_snapshot
run
```

Para observar as syscalls:

```bash
strace -f -e trace=openat,read,close ./build/sysmonitor
```

## Análise de símbolos

```bash
nm -n build/sysmonitor | grep ' sm_'
objdump -d -Mintel build/metrics.o
```

## Convenção ABI

Não alterar a ordem dos argumentos públicos sem atualizar simultaneamente o header, a implementação Assembly e os testes. Funções Assembly devem preservar registradores callee-saved utilizados. Funções que retornam `double` devem retornar o valor em `XMM0`.
