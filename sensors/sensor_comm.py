import time
import serial_port
import sys
import json
import argparse
import threading

# TODO:
# - une commande pour fixer la période en ms
# - une commande pour récupérer les infos.
# - preparer et vérifier pour le 433
# - on enregistre les opérations dans des fichiers json, associés au dragino id.
## TODO: une lib dragino/chirpstack/thingsboard
# port = '/dev/tty.usbserial-FTGVJ596'
# password = 'BB7C05' # DDS20-LB
# password = '0AE571' # PS-LB
# password = 'E7A62A' # WQS-LB
# password = '9639A0' # SW3L-LB-004

class Dragino:

    def __init__(self, port_path, baudrate):
        self.port = None
        self.port_path = port_path
        self.baudrate = baudrate

        self.answers = ['']
        self.new_line = True
        self.pending_send_msg = []
        self.lock = threading.Lock()

    def connect(self):
        self.port = serial_port.SerialPort('draguino', self.port_path, self.baudrate)
        self.port.attach_read_handler(self.new_bytes)
        if not self.port.start():
            print(f'[Fatal Error] while opening serial port {self.port_path}')
            sys.exit(1)

    def close(self):
        print()
        self.port.close()
        self.port = None

    def check_joined(self):
        for a in self.answers:
            if 'AT+DEBUG' in a:
                return True
        return False

    def authentication(self, password):
        time.sleep(5)
        a_nb = len(self.answers)
        self.send('AT+DADDR=?', sleep=1)
        time.sleep(1)
        authenticated = True
        for a in self.answers[a_nb:]:
            if 'Incorrect Password' in a:
                authenticated = False
                break
        if authenticated: return True
        comm = self.send(password, sleep=5, check_answer='Correct Password', try_nb=5)
        return comm

    def push_byte(self, b):
        c = chr(b)
        if c == '\n': 
            self.new_line = True
            for msg in self.pending_send_msg:
                self.answers.append('> ' + msg)
            self.pending_send_msg = []
            return
        elif c == '\r': 
            return
        else: 
            if self.new_line: 
                print('')
                print('< ', end='', flush=True)
                self.answers.append('< ')
                self.new_line = False
            self.answers[-1] += c
            print(c, end='', flush=True)

    def push_send_msg_to_exchange(self, msg):
        if self.new_line:
            self.answers.append('> ' + msg)
        else:
            self.pending_send_msg.append(msg)

    def new_bytes(self, msg):
        self.lock.acquire()
        for b in msg: self.push_byte(b)
        self.lock.release()

    def send(self, str, sleep=0, check_answer=None, try_nb=0):
        print(f'\n[Sending] {str}')
        if self.port is None:
            print('[Error] serial port not connected')
            return False
        msg = (str+'\r\n').encode("ascii")
        if check_answer is None:
            print(f'\n> {str}')
            self.lock.acquire()
            self.port.send(msg)
            self.lock.release()
            self.push_send_msg_to_exchange(str)
            if sleep > 0: time.sleep(sleep)
        else:
            for i in range(try_nb):
                print(f'> {str} (try {i+1}/{try_nb})')
                a_nb = len(self.answers)
                self.lock.acquire()
                self.port.send(msg)
                self.lock.release()
                self.push_send_msg_to_exchange(str)
                time.sleep(max(sleep, 0.5))
                for a in self.answers[a_nb:]:
                    if check_answer in a:
                        return True
            print(f'\n[Failed to receive expected answer "{check_answer}" after {try_nb} tries]')
            return False

def reconfigure(password, port_path, baudrate=9600, frequency1=868100000, frequency2=869525000, history_file = 'draguino_config.json'):
    if frequency1 not in [433175000, 433375000, 433375000, 868100000]:
        print('[Fatal Error] frequency must be 433175000 or 868100000')
        sys.exit(1)
    
    draguino = Dragino(port_path, baudrate)
    draguino.connect()
    draguino.authentication(password)
    # send('AT+MODEL=?', sleep=2)
    
    draguino.send(f'AT+CHS={frequency1}', sleep=1, check_answer='OK', try_nb=3)
    draguino.send(f'AT+RX2FQ={frequency2}', sleep=1, check_answer='OK', try_nb=3)
    draguino.send('AT+NJM=0', sleep=1, check_answer='OK', try_nb=3)
    draguino.send('ATZ')
    time.sleep(10)
    try_nb = 20
    while try_nb > 0 and not draguino.check_joined():
        print('\n[Waiting for boot]')
        time.sleep(7)
        try_nb -= 1
    if try_nb == 0:
        print('\n[Error] sensor not booted')
        draguino.close()
        sys.exit(1)
    time.sleep(5)
    draguino.authentication(password)
    draguino.send('AT+ADR=0', sleep=1, check_answer='OK', try_nb=3)
    draguino.send('AT+DR=0', sleep=1, check_answer='OK', try_nb=3)
    draguino.send('AT+CFG', sleep=2, check_answer='OK', try_nb=3)
    draguino.send('ATZ')
    draguino.close()

    with open(history_file, 'w') as f:
        json.dump(draguino.answers, f, indent=4)

def check_configuration(password, port_path, baudrate=9600):
    print(f'\n[Checking configuration] password: {password}, port: {port_path}, baudrate: {baudrate}')
    draguino = Dragino(port_path, baudrate)
    draguino.connect()
    draguino.authentication(password)
    draguino.send('AT+CFG', sleep=2, check_answer='OK', try_nb=3)
    draguino.close()

def calibrate_turbidity(password, port_path, calib_type, baudrate=9600):
    print(f'\n[Calibration] {calib_type} sur {port_path}')
    draguino = Dragino(port_path, baudrate)
    draguino.connect()
    draguino.authentication(password)
    cmd = 'AT+CALZD4=0' if calib_type == 'min' else 'AT+CALZD4=1'
    draguino.send(cmd, sleep=10, check_answer='OK', try_nb=3)
    draguino.close()

def set_transmission_period(password, port_path, baudrate=9600, period_ms=60000):
    draguino = Dragino(port_path, baudrate)
    draguino.connect()
    draguino.authentication(password)
    draguino.send(f'AT+TDC={period_ms}', sleep=2, check_answer='OK', try_nb=3)
    draguino.close()

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Sensor Management Tool")
    parser.add_argument("--password", default=None, help="sensor password")
    parser.add_argument("--port", default=None, help="the port path for the dragino serial connection")
    parser.add_argument("--baudrate", default=9600, help="baudrate for the dragino serial connection (default is 9600 bauds, the default value for all dragino sensors)")
    parser.add_argument("--frequency", default=433175000, help="frequency for the dragino sensor (default is 433175000 Hz), must be 433175000, 433375000, 433575000 or 868100000")
    parser.add_argument("--set-transmission-period", default=None, help="set the transmission period in seconds")
    parser.add_argument("--set-turbidity-calib", default=None, help="set the turbidity calibre min or max")

    parser.add_argument("--reconfigure", action="store_true", help="Reconfiguration of the sensor")
    parser.add_argument("--check-config", action="store_true", help="Get the current configuration of the sensor")
    args = parser.parse_args()

    if args.port is None:
        print('Please provide the serial port path with --port')
        sys.exit(1)

    if args.password is not None and args.set_turbidity_calib is not None :
        print("===================== Turbidity !")
        calibrate_turbidity(args.password, args.port, args.set_turbidity_calib)
        sys.exit(1)
    baudrate = 9600
    if args.baudrate != 9600: baudrate = int(args.baudrate)

    if args.password is not None and args.reconfigure:
        if int(args.frequency) not in [ 433175000, 433375000, 433575000, 868100000 ]:
            print('[Fatal Error] frequency must be 433175000, 433375000, 433575000 or 868100000')
            sys.exit(1)
        if int(args.frequency) in [ 433175000, 433375000, 433575000 ]:
            frequency1 = int(args.frequency)
            frequency2 = 434665000
        elif int(args.frequency) in [ 868100000 ]:
            frequency1 = int(args.frequency)
            frequency2 = 869525000
        else:
            print('[Fatal Error] frequency must be 433175000, 433375000, 433575000 or 868100000')
            sys.exit(1)
        reconfigure(args.password, args.port, baudrate, frequency1=frequency1, frequency2=frequency2)
        sys.exit(0)

    if args.password is not None and args.check_config:
        check_configuration(args.password, args.port, baudrate)
        sys.exit(0)

    if args.password is not None and args.set_transmission_period is not None:
        period = int(args.set_transmission_period) * 1000 # in seconds
        if period < 5000:
            print('Transmission period must be at least 5 seconds')
            sys.exit(1)
        set_transmission_period(args.password, args.port, baudrate, period)
        sys.exit(0)

        
