# API C / Assembly

As declarações públicas estão em `include/sysmonitor.h`.

## `sm_read_file`

```c
long sm_read_file(const char *path, char *buffer, size_t capacity);
```

- `RDI`: caminho.
- `RSI`: buffer de destino.
- `RDX`: capacidade do buffer.
- Retorno `RAX`: quantidade de bytes lidos ou `-errno`.
- O buffer recebe terminador NUL quando a leitura é bem-sucedida.

A função utiliza `openat(AT_FDCWD, path, O_RDONLY)`, `read` e `close` via syscall.

## `sm_parse_u64`

```c
uint64_t sm_parse_u64(const char *text, const char **endptr);
```

Ignora espaços e tabulações iniciais e converte dígitos decimais. `endptr` recebe o primeiro caractere posterior aos dígitos.

## `sm_percent_u64`

```c
uint64_t sm_percent_u64(uint64_t part, uint64_t total);
```

Calcula `part * 100 / total`, retornando zero quando `total` for zero.

## `sm_cpu_percent`

```c
double sm_cpu_percent(uint64_t total_delta, uint64_t idle_delta);
```

Calcula `(total_delta - idle_delta) * 100 / total_delta`. Retorna `double` em `XMM0` conforme a ABI.

## `sm_rate_kbps`

```c
double sm_rate_kbps(uint64_t byte_delta, uint64_t elapsed_ms);
```

Calcula KB/s usando `byte_delta * 1000 / elapsed_ms / 1024`.
