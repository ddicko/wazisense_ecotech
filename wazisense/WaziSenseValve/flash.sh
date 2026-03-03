#!/usr/bin/bash
PORT=${1:-/dev/ttyUSB0}
arduino-cli upload -p $PORT --fqbn arduino:avr:pro:cpu=8MHzatmega328 --input-dir build  -v -v
