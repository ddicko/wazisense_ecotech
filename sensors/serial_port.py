import sys
import threading
import time
import serial
import os
import traceback

# affiche les octets envoyés et reçus
serial_port_send_debug = False
serial_port_read_debug = False

class SerialPort:
    def __init__(self, name, port, speed, stop_bits=serial.STOPBITS_TWO):
        self.name = name
        self.port_path = port
        self.speed = speed
        self.stop_bits = stop_bits
        self.sending = None
        self.reading = None
        
        self.sending_lock = threading.Lock()
        self.reading_lock = threading.Lock()
        self.reset_connection_lock = threading.Lock()

        self.sending_queue = None
        self.reading_queue = None

        self.read_handlers = []
        self.port = None
        self.active = False
        self.state = 'sleeping'

    def start(self, with_reading_queue = False):
        try:
            self.port = serial.Serial(port=self.port_path, baudrate=self.speed, timeout=0, stopbits=self.stop_bits)
        except:
            print(f'{self.name} serial port opening error : {self.port_path}')
            self.port = None
            self.state = 'error'
            return False
        # print(self.port.get_settings())
        if not self.port.isOpen():
            print(f'Failed to open {self.port_path}')
            self.state = 'error'
            return False
        self.active = True
        self.sending_queue = []
        if with_reading_queue: self.reading_queue = []
        self.sending = threading.Thread(target=self.sending_thread)
        self.reading = threading.Thread(target=self.reading_thread)
        self.reading.start()
        self.sending.start()
        print(f'{self.name} serial port initialized on {self.port_path}')
        self.state = 'running'
        return True

    def close(self):
        self.active = False
        self.reading.join()
        self.sending.join()
        if self.sending_queue is not None and len(self.sending_queue) > 0:
            self.sending_thread(one_time=True)
        time.sleep(1.0)
        if self.port is not None:
            self.port.close()
            self.port = None
        self.state = 'sleeping'
        print(f'{self.name} serial port closed')

    def reset_connection(self, from_thread='reading'):
        if self.reset_connection_lock.locked(): return
        if self.port == None: return
        self.reset_connection_lock.acquire()
        print(f'{self.name} resetting serial connection')
        self.active = False
        if from_thread != 'reading': self.reading.join()
        if from_thread != 'writing': self.sending.join()
# TODO on ne vide pas les file d'attente pour continuer la transmission (?)
#        if self.sending_queue is not None and len(self.sending_queue) > 0:
#            self.sending_thread(one_time=True)
        self.sending_queue = []
        self.port.close()
        self.port = None
        time.sleep(0.100)
        timout = 10.0
        while timout > 0 and not self.start(with_reading_queue = self.reading_queue is not None):
            time.sleep(0.100)
            timout -= 0.100
            if timout > 0:
                print('retrying to open serial port')
        if self.port is None or not self.port.isOpen():
            self.active = False
            print(f'impossible to reset serial connexion')
        self.reset_connection_lock.release()

    def attach_read_handler(self, h):
        self.read_handlers.append(h)

    def send(self, byte_list):
        self.sending_lock.acquire()
        for b in byte_list:
            self.sending_queue.append(b)
        self.sending_lock.release()
        
    def available_data(self):
        if self.reading_queue is None: return 0
        return len(self.reading_queue)
    
    def pop_data(self):
        if self.reading_queue is not None and len(self.reading_queue) > 0:
            return self.reading_queue.pop(0)
        else:
            return None

    def sending_thread(self, one_time=False):
        while (self.active or one_time):
            if self.sending_queue is not None and self.port is not None:
                try:
                    self.sending_lock.acquire()
                    if len(self.sending_queue) > 0:
                        self.port.write(self.sending_queue)
                        if serial_port_send_debug: print(f'[[ send {[ hex(int(b)) for b in self.sending_queue]} ]]')
                        self.sending_queue = []
                    self.sending_lock.release()
                except:
                    traceback.print_exc()
                    if self.sending_lock.locked(): self.sending_lock.release()
                    print(f'self.port.isOpen() : {self.port.isOpen()}')
                    self.state = 'error'
                    return
            one_time = False
            time.sleep(0.001)

    def reading_thread(self):
        while (self.active):
            if self.port is not None:
                try:
                    if self.port.in_waiting > 0:
                        bytes = self.port.read(self.port.in_waiting)
                        if serial_port_read_debug: print(f'[[ receive {[ hex(int(b)) for b in bytes]} ]]')
                        if self.reading_queue is not None:
                            self.reading_lock.acquire()
                            for b in bytes: 
                                self.reading_queue.append(b)
                            self.reading_lock.release()
                        for h in self.read_handlers:
                            h(bytes)
                except:
                    traceback.print_exc()
                    if self.reading_lock.locked(): self.reading_lock.release()
                    print(f'self.port.isOpen() : {self.port.isOpen()}')
                    self.state = 'error'
                    return
            time.sleep(0.001)

if __name__ == '__main__':

    count = 0
    rx_error_count = 0
    rx_paquet_size = 64
    tx_error_count_b0 = 0
    tx_error_count_b1 = 0
    last_tx_error_count = 0
    last_b = rx_paquet_size-1
    debug = False
    def new_bytes(b):
        global count, last_b, tx_error_count_b0, tx_error_count_b1, rx_error_count
        if last_b == rx_paquet_size-1:
            tx_error_count_b0 = b
            last_b = 0
        elif last_b == 0:
            tx_error_count_b1 = b
            last_b = 1
        else:
            if b != ((last_b + 1) % rx_paquet_size):
                if debug:
                    print(f'({b}!={last_b}|{b-((last_b + 1) % rx_paquet_size)})', end='')
                    sys.stdout.flush()
                rx_error_count += 1
            last_b = b
    #   print(bytes, end=' ')
    #   sys.stdout.flush()
        if count % 10000 == 0:
            print('.', end='')
            sys.stdout.flush()
            count = 0
        count += 1

#    port = serial.Serial(port='/dev/tty.usbmodem101', baudrate=115200, timeout=0)
    port = serial.Serial(port='/dev/tty.usbmodem101')
    print('port opened')

    last_display_t = time.time()
    last_t = time.time()
    mean_delta_t = 0
    tx_count = 0
    rx_count = 0
    tx_packet_size = 64
    tx_bytes = []
    for i in range(tx_packet_size): tx_bytes.append(i)
    try:
        while True:
            sys.stdout.flush()
            N = port.write(tx_bytes)
            port.flushOutput()
            tx_count += len(tx_bytes)
            sys.stdout.flush()

            port.flushInput()
            if port.in_waiting > 0:
                bytes = port.read(port.in_waiting)
                for b in bytes: 
                    new_bytes(b)
                rx_count += len(bytes)

            dt = time.time() - last_t
            last_t = time.time()
            mean_delta_t = 0.99 * mean_delta_t + 0.01 * dt
            if time.time() - last_display_t > 10.0:
                dt_display = time.time() - last_display_t
                print()
                os.system('date')
                print(f'  - mean delta t = {mean_delta_t*1000:.6f} ms ; {1.0/mean_delta_t/1000:.2f} KHz')
                print(f'  - tx freq = {tx_count/1000000/dt_display:.3f} Mhz ; rx freq = {rx_count/1000000/dt_display:.3f} Mhz')
                tx_count = 0
                rx_count = 0
                print(f'  - rx_error_count = {rx_error_count}')
                rx_error_count = 0
                tx_error_count = tx_error_count_b0 + tx_error_count_b1*256
#                print(f'  - tx_error_count = {tx_error_count-last_tx_error_count}')
                print(f'  - tx_error_count global = {tx_error_count}')
                last_tx_error_count = tx_error_count
                sys.stdout.flush()
                last_display_t = time.time()

    except KeyboardInterrupt:
        port.close()
        print('port closed')
    sys.exit(0)

    print("***** Serial Module Test *****")
    sp = SerialPort('test', '/dev/tty.usbmodem101', 115200)
#    sp.attach_read_handler(lambda bytes: new_bytes(bytes))

#augmenter la vitesse du serialUSB
#https://copperhilltech.com/blog/how-to-use-the-native-usb-of-the-arduino-due-for-highspeed-communication/

    sp.start(with_reading_queue=True)

    try:
        while True:
            if sp.available_data() > 0:
                while sp.available_data() > 0:
                    new_bytes(sp.pop_data())
            time.sleep(0.001)
    except KeyboardInterrupt:
        sp.close()
