import sys
import subprocess
import time
import select
import socket
import os

log_file = '/home/alanwells/scripts/startup-log.txt'

def log(msg):
    os.system(f"echo `date` : {msg} >> {log_file}")

last_internet_ok_time = 0

def internet_ok_age():
    return time.time() - last_internet_ok_time

def internet_ok():
    global last_internet_ok_time
    try:
        socket.create_connection(("8.8.8.8",53), timeout=3)
        last_internet_ok_time = time.time()
        return True
    except OSError:
        return False

def launch_autossh():
    os.system('su -c /home/alanwells/scripts/clean-connection-on-server.sh alanwells')
    autossh = subprocess.Popen(['su','-c','/home/alanwells/scripts/autossh-script.sh','alanwells'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    log('autossh launched')
    timeout = 5
    while timeout > 0:
        rlist, _, _ = select.select([autossh.stdout], [], [], 0.5)  # Timeout 0.5s
        if autossh.stdout in rlist:
            line = autossh.stdout.readline().strip()
            log("  -autossh>" + line)
            if line.startswith('Warning: remote port forwarding failed for listen port'):
                log('autossh failure')
                return None            
        time.sleep(1)
        timeout -= 1
    return autossh

def launch_ssh_rev_tunnel():
    autossh_process = launch_autossh()
    if autossh_process:
        log('autossh ok')
        return autossh_process
    else:
        log('launch autossh try 2 (hoping that it cut the occupation of the server port)')
        log('kill old autossh')
        os.system('pkill autossh')
        time.sleep(1)
        autossh_process = launch_autossh()
        if autossh_process:
            log('autossh ok')
            return autossh_process
        else:
            return None



##################################################################
    
def setup():
    os.system(f'rm -f {log_file}')
    os.system(f'touch {log_file}') 
    
def loop():
    last_synchro = None
    synchro_delay = 10
    
    tunnel_launched = False
    autossh_process = None

    last_internet_check = time.time()
    check_delay = 10  # Vérifier toutes les 10 secondes au lieu de 30
    relaunch_delay = 30  # Relancer après 30 secondes sans Internet au lieu de 119
    last_relaunch = 0
    
    while True:
        # Vérifier si autossh est toujours vivant
        if tunnel_launched and autossh_process is not None:
            if autossh_process.poll() is not None:
                log(f'autossh process died with code {autossh_process.returncode}')
                tunnel_launched = False
                autossh_process = None
        
        if not tunnel_launched:
            if internet_ok():
                log('internet ok, launch ssh tunnel')
                autossh_process = launch_ssh_rev_tunnel()
                if autossh_process:
                    log('ssh tunnel ok')
                    tunnel_launched = True
                    last_relaunch = time.time()
                else:
                    log('ssh tunnel failed')
            else:
                log("wait for internet")
                
        if time.time() - last_internet_check > check_delay:
            last_internet_check = time.time()
            if not internet_ok() and internet_ok_age() > relaunch_delay:
                log('internet down for too long, restarting tunnel')
                if autossh_process:
                    log('killing autossh process')
                    autossh_process.terminate()
                    time.sleep(2)
                    if autossh_process.poll() is None:
                        autossh_process.kill()
                tunnel_launched = False
                autossh_process = None

        time.sleep(1)

setup()
loop()

