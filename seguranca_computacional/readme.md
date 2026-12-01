https://github.com/thecynetx/PASSPRO.git 


 sudo tcpdump -i any -nn -s 0 -U \
  -w ~/Documentos/GitHub/computer-science-journey/seguranca_computacional/testeAvancado/captura.pcap
  'host 192.168.0.130 and host 192.168.0.163 and tcp port 22'


sudo systemctl stop suricata 
sudo rm -f /var/log/suricata/fast.log /var/log/suricata/eve.json /var/log/suricata/stats.log
sudo systemctl start suricata
sudo systemctl status suricata --no-pager | head -3
