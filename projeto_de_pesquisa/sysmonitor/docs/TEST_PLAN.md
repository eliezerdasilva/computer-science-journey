# Plano de testes

## Testes automatizados das rotinas Assembly

Executar `make test`. O teste cobre:

- conversão decimal com espaços iniciais;
- conversão decimal com tabulação;
- conversão decimal de zero;
- percentual com denominador normal e zero;
- CPU com deltas 100/25 (75% de atividade);
- taxa de rede com 1024 bytes em 1000 ms (1 KB/s).

## Testes de integração

- Abrir `/proc/meminfo` e validar `MemTotal` maior que zero.
- Validar `MemAvailable <= MemTotal`.
- Confirmar que uptime é não negativo.
- Aguardar duas atualizações e observar CPU diferente de zero quando houver atividade.
- Confirmar que interfaces de rede são listadas quando presentes.
- Confirmar que processos são listados sem exigir root.
- Confirmar que partições são listadas.
- Verificar comportamento quando sensor térmico não está disponível.

## Testes manuais de interface

- Abrir e fechar a janela normalmente.
- Verificar atualização a cada segundo.
- Verificar gráficos de CPU e RAM.
- Redimensionar a janela e usar rolagem.
- Testar em sessão Wayland e X11, quando disponíveis.
