# Especificação de requisitos

## Objetivo

Implementar um monitor gráfico de recursos do Linux x86-64, com rotinas de baixo nível e cálculos numéricos em Assembly NASM e interface em C/GTK 4.

## Requisitos funcionais

- RF01: exibir utilização agregada da CPU.
- RF02: exibir utilização por núcleo lógico.
- RF03: exibir modelo e quantidade de CPUs lógicas.
- RF04: exibir RAM total, usada, disponível, livre, buffers e cache.
- RF05: exibir utilização de SWAP.
- RF06: listar processos com PID, nome, estado e RSS.
- RF07: exibir espaço total, usado e disponível dos sistemas de arquivos selecionados.
- RF08: exibir tráfego RX/TX por interface de rede.
- RF09: exibir uptime.
- RF10: exibir temperatura quando o kernel disponibilizar sensor térmico.
- RF11: atualizar indicadores periodicamente.
- RF12: apresentar histórico recente de CPU e RAM.

## Requisitos não funcionais

- RNF01: executar em Linux x86-64.
- RNF02: utilizar NASM para as rotinas Assembly.
- RNF03: seguir System V AMD64 ABI na integração C/Assembly.
- RNF04: não depender de comandos externos como `top`, `free` ou `ip` para coletar métricas.
- RNF05: não exigir root para as funcionalidades comuns.
- RNF06: manter separação entre interface, coleta e primitivas de baixo nível.
- RNF07: tratar arquivos e sensores indisponíveis sem encerrar abruptamente a aplicação.

## Fora do escopo desta versão

- Encerrar ou sinalizar processos.
- Alterar prioridades de processos.
- Overclock, controle de ventoinhas ou alteração de parâmetros de hardware.
- Persistência histórica em banco de dados.
- Monitoramento remoto.
