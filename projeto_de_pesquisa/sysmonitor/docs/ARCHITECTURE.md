# Arquitetura do SysMonitor 2.0

## Visão geral

O sistema possui três camadas lógicas:

1. **Interface (C/GTK 4):** widgets, gráficos, tabelas, temporizador e apresentação.
2. **Coleta e integração (C):** coordena a leitura das fontes do Linux e preenche `SmSnapshot`.
3. **Primitivas de baixo nível (NASM):** syscalls de arquivo e rotinas numéricas reutilizáveis.

A interface não interpreta diretamente `/proc`. Ela recebe uma estrutura `SmSnapshot` preenchida pela camada de coleta.

## Fluxo de atualização

1. O temporizador GTK solicita uma atualização a cada 1000 ms.
2. Uma `GTask` executa `sm_collect_snapshot` em uma thread de trabalho.
3. O snapshot anterior é utilizado para calcular deltas de CPU e rede.
4. O Assembly calcula percentuais e taxas.
5. O callback de conclusão retorna à thread principal e atualiza rótulos, listas e históricos gráficos.

## Fontes de dados

| Fonte | Dados |
|---|---|
| `/proc/stat` | contadores agregados e por CPU lógica |
| `/proc/meminfo` | RAM, cache, buffers e swap |
| `/proc/uptime` | tempo desde o boot |
| `/proc/cpuinfo` | modelo do processador |
| `/proc/net/dev` | bytes RX/TX por interface |
| `/proc/[PID]/status` | nome, estado e RSS de processos |
| `/proc/mounts` + `statvfs` | sistemas de arquivos montados |
| `/sys/class/thermal/thermal_zone*/temp` | temperatura, quando disponível |

## Responsabilidades Assembly

- `sm_read_file`: abre, lê e fecha um arquivo com syscalls Linux x86-64.
- `sm_parse_u64`: converte sequência decimal em inteiro sem sinal.
- `sm_percent_u64`: calcula percentual inteiro.
- `sm_cpu_percent`: calcula percentual de tempo não ocioso a partir de deltas.
- `sm_rate_kbps`: converte delta de bytes e tempo decorrido em KB/s.

## Segurança e robustez

- Os caminhos lidos são arquivos de informação do sistema.
- Buffers têm capacidade fixa e leitura limitada a `capacity - 1`, com NUL final.
- Erros de abertura/leitura são retornados como valores negativos equivalentes a `-errno`.
- A aplicação não exige privilégios de root para as métricas comuns.
- A leitura de processos pode falhar para entradas que desaparecem durante a enumeração; essas entradas são ignoradas.
