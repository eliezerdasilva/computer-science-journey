# SysMonitor 2.0

**Monitor de recursos Linux com núcleo em Assembly x86-64 (NASM) e interface gráfica em C/GTK 4.**

O SysMonitor coleta métricas do Linux, calcula indicadores e apresenta um painel atualizado periodicamente. O projeto foi organizado para fins acadêmicos, com separação entre a camada de baixo nível (Assembly) e a interface gráfica (C/GTK).

## Funcionalidades

- CPU: utilização agregada e por núcleo lógico, modelo e quantidade de CPUs lógicas.
- Memória: RAM total, usada, disponível, livre, buffers, cache e SWAP.
- Processos: PID, nome, estado e memória residente (até 128 entradas por atualização).
- Armazenamento: sistemas de arquivos montados em dispositivos `/dev`, espaço total/usado/disponível.
- Rede: bytes recebidos/enviados e taxas aproximadas em KB/s por interface (loopback omitida).
- Uptime: dias, horas, minutos e segundos.
- Temperatura: primeiro sensor disponível em `/sys/class/thermal`, quando exposto pelo kernel.
- Gráficos de histórico recente para CPU e RAM.

## Arquitetura

- `src/asm/syscalls.asm`: leitura de arquivos com `openat`, `read` e `close` via syscalls Linux x86-64.
- `src/asm/metrics.asm`: conversão decimal, percentuais, cálculo de uso de CPU e taxas de rede.
- `src/c/collector.c`: coordena a coleta e transforma os dados do sistema em uma estrutura `SmSnapshot`. Usa os helpers Assembly para leitura e operações numéricas; usa APIs POSIX/Linux para enumerar diretórios de processos, consultar `statvfs`, `uname` e localizar sensores.
- `src/c/main.c`: interface GTK 4, gráficos, tabelas e atualização periódica.
- `include/sysmonitor.h`: contrato de dados e API C/Assembly.

> Transparência acadêmica: o núcleo de baixo nível e os cálculos numéricos centrais estão em Assembly. A camada C faz a orquestração da coleta e a interface GTK; para processos, armazenamento e metadados do host utiliza APIs POSIX/Linux (`opendir`, `statvfs`, `uname`, `glob`). Portanto, esta versão é um sistema híbrido C/Assembly, não uma aplicação inteiramente escrita em Assembly.

## Requisitos

- Linux x86-64 (Debian 12/13 ou distribuição equivalente).
- NASM.
- GCC ou Clang.
- GNU binutils / linker.
- GTK 4 e `pkg-config`.
- `make`.

No Debian/Ubuntu:

```bash
sudo apt update
sudo apt install build-essential nasm binutils make pkg-config libgtk-4-dev gdb
```

## Compilar e executar

Na raiz do repositório:

```bash
make clean
make
./build/sysmonitor
```

Ou:

```bash
make run
```

Testar os helpers Assembly:

```bash
make test
```

Depurar:

```bash
gdb ./build/sysmonitor
```

Inspecionar chamadas de sistema:

```bash
strace -f -e trace=openat,read,close ./build/sysmonitor
```

## Limitações conhecidas

- O percentual por núcleo começa em zero e passa a ter valor após a segunda amostra.
- A lista de processos é limitada a 128 entradas por atualização e mostra RSS, não memória virtual.
- A taxa de rede depende de duas amostras; interfaces que aparecem/desaparecem podem ficar sem taxa na primeira leitura.
- O armazenamento considera dispositivos cujo caminho começa com `/dev/`; pseudo-filesystems e volumes não convencionais podem não aparecer.
- A temperatura depende dos sensores e drivers expostos em `/sys/class/thermal`.
- A coleta é executada em uma `GTask` de trabalho; a atualização dos widgets permanece na thread principal do GTK. Isso evita bloquear o ciclo de eventos durante a leitura das métricas.
- Os valores de CPU são estimativas calculadas a partir dos contadores cumulativos de `/proc/stat`.

## Estrutura

```text
sysmonitor-v2/
├── Makefile
├── README.md
├── LICENSE
├── include/sysmonitor.h
├── src/
│   ├── asm/
│   │   ├── syscalls.asm
│   │   └── metrics.asm
│   └── c/
│       ├── collector.c
│       └── main.c
├── docs/
└── tests/
```

## Convenção de chamada

A integração segue a System V AMD64 ABI:

- argumentos inteiros/p ponteiros: `RDI`, `RSI`, `RDX`, `RCX`, `R8`, `R9`;
- retorno inteiro: `RAX`;
- retorno `double`: `XMM0`;
- registradores callee-saved: `RBX`, `RBP`, `R12`–`R15` devem ser preservados pelas funções Assembly que os utilizarem.

## Licença

MIT. Consulte `LICENSE`.
