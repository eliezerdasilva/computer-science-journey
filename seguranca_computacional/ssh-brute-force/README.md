# SSH Brute Force — Suricata vs. Inspeção Manual

Experimento controlado que compara a detecção automática de força bruta SSH pelo **Suricata** (IDS por assinatura/limiar) com a **inspeção manual** do mesmo tráfego via **tcpdump/Wireshark**. O ataque é executado por um script Python próprio (Paramiko) em dois ritmos: **rápido** e **lento**.

## Objetivo

Verificar em que condições o Suricata reconhece um ataque de força bruta SSH e comparar esse resultado com o que a inspeção manual do tráfego revela. A hipótese central é que a detecção por limiar tem limitação estrutural dupla: contra ataques de baixa taxa, pode não alertar; contra ataques muito acelerados, pode classificar o evento apenas como anomalia de protocolo (`invalid banner`) em vez de força bruta, devido ao mecanismo nativo `PerSourcePenalties` do OpenSSH.

## Ambiente

- **Atacante**: `192.168.0.130` — script Python (Paramiko).
- **Alvo**: `192.168.0.163` — Debian com `openssh-server`, Suricata (modo IDS passivo, ruleset Emerging Threats Open) e tcpdump, monitorando a interface `enp3s0`.
- Rede local isolada, sem acesso à internet durante os testes.
- Captura filtrada por: `host 192.168.0.130 and host 192.168.0.163 and tcp port 22`.

## Estrutura do repositório

ssh-brute-force/
├── README.md
├── src/
│   ├── attack.py
│   ├── attack.log
│   └── wordlist.txt
├── configs/
│   ├──local.rules 
│   └──suricata.yaml
└── logs/
    ├── rapido/
    │   ├── suricata-fast.log
    │   ├── suricata-eve.json
    │   ├── suricata-stats.log
    │   ├── pacote.csv    
    │   └── captura.pcap
    └── lento/
        ├── suricata-fast.log
    │   ├── suricata-eve.json
    │   ├── suricata-stats.log
    │   ├── pacote.csv    
    │   └── captura.pcap

## Como reproduzir

1. **No alvo**: instalar `openssh-server`, Suricata e tcpdump; garantir `PasswordAuthentication yes` no `sshd_config`; carregar a regra de força bruta em `configs/`.

2. **Limpar os logs do Suricata** antes de cada rodada, para que os resultados do modo rápido e do modo lento não se misturem:
   ```bash
   sudo systemctl stop suricata
   sudo rm -f /var/log/suricata/fast.log /var/log/suricata/eve.json /var/log/suricata/stats.log
   sudo systemctl start suricata

3. **Iniciar a captura** no alvo:
   ```bash
   sudo tcpdump -i enp3s0 -nn -s 0 -U -w captura.pcap \
     'host 192.168.0.130 and host 192.168.0.163 and tcp port 22'

4. Executar o ataque no atacante
	python3 src/attack.py 0    # modo rápido: sem intervalo entre tentativas
    python3 src/attack.py 2    # modo lento: 2 segundos entre tentativas

5. Coletar os resultados: fast.log e eve.json do Suricata, captura.pcap do tcpdump e attack.log do script.

6. Analisar no Wireshark com os filtros:

    Tentativas: tcp.flags.syn == 1 && tcp.flags.ack == 0

    Banner SSH: ssh.protocol

    Payload: tcp.len > 0


## Resultados principais

    Wireshark (manual): o ataque é visível desde a primeira tentativa em ambos os ritmos; cada SYN é uma tentativa independente (portas efêmeras distintas), e o banner SSH-2.0-paramiko_5.0.0 confirma que a conexão atingiu a camada SSH. A inspeção não depende de limiar.

    Suricata (automático): só alerta quando o número de conexões estabelecidas do mesmo IP atinge 5 em 60 segundos. No modo lento, o alerta é tardio (proporcional ao ritmo); abaixo do limiar, não há alerta.

    Efeito PerSourcePenalties: em taxa muito elevada, o OpenSSH corta a conexão antes do banner; o Suricata reporta apenas invalid banner, não força bruta. Por isso os dois ritmos foram calibrados para permitir a troca de banner.

    Conclusão: o Suricata vê taxa e estado da conexão; o Wireshark vê padrão. As abordagens são complementares, não substitutas.