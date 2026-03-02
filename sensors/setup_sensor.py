import argparse
import sys
import sensor_comm
import sensor_mngt
import json

tb_user = 'info@ecotechmali.com'
tb_password = 'Thingsboard-ETM-2025!'

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description='Sensor Setup Tool. Ex: python setup_sensor.py --password 3AF8D2 --port /dev/tty.usbserial-FTGVJ6DI --name toto --profile DRAGINO-DDS20-LB-433 --doc "doc de toto" --transmission-period 600 --frequency 433')
    parser.add_argument("--password", default=None, help="sensor password")
    parser.add_argument("--port", default=None, help="the port path for the dragino serial connection")
    parser.add_argument("--baudrate", default=9600, help="baudrate for the dragino serial connection (default is 9600 bauds, the default value for all dragino sensors)")
    parser.add_argument("--transmission-period", default=None, help="Defines the data transmission period (second)")
    parser.add_argument("--frequency", default=433, help="frequency for the dragino sensor (default is 433175000 Hz)")
    parser.add_argument("--name", default=None, help="Name for the sensor (to be used in ThingsBoard)")
    parser.add_argument("--profile", default=None, help="Profile for the sensor")
    parser.add_argument("--doc", default=None, help="Description for the sensor")
    parser.add_argument("--force", action="store_true", help="Force mode (delete existing items during architecture creation)")
    args = parser.parse_args()

    if args.password is None:
        print('Please provide the sensor password with --password')
        sys.exit(1)

    if args.port is None:
        print('Please provide the serial port path with --port')
        sys.exit(1)

    if args.name is None:
        print('Please provide a name for the sensor (to be used in ThingsBoard) with --name')
        sys.exit(1)
    
    if args.profile is None:
        print('Please provide a profile for the sensor with --profile')
        sys.exit(1)

    if args.doc is None:
        print('Please provide a description for the sensor with --description "description here"')
        sys.exit(1)

    baudrate = 9600
    if args.baudrate != 9600: baudrate = int(args.baudrate)

    # set transmission period if requested
    if args.transmission_period is not None:
        period = int(args.transmission_period) * 1000 # in seconds
        if period < 5000:
            print('Transmission period must be at least 5 seconds')
            sys.exit(1)
        sensor_comm.set_transmission_period(args.password, args.port, baudrate, period)

    # launch sensor reconfigutation
    if int(args.frequency) == 433:
        frequency1 = 433175000
        frequency2 = 434665000
    elif int(args.frequency) == 868:
        frequency1 = 868100000
        frequency2 = 869525000
    else:
        print('[Fatal Error] frequency must be 433 or 868')
        sys.exit(1)
    sensor_comm.reconfigure(args.password, args.port, baudrate, frequency1=frequency1, frequency2=frequency2)

    sensor_mngt.create_sensor_architecture_procedure(tb_user, tb_password, 'draguino_config.json', args.name, args.profile, args.doc, force=args.force)





