#!/usr/bin/bash

# Vérifier qu'un identifiant a été fourni en argument
if [ -z "$1" ]; then
    echo "Erreur: Aucun identifiant fourni." >&2
    echo "Usage: $0 <identifiant>" >&2
    exit 1
fi

echo "=== Extraction des clés pour: $1 ==="
python3 ../extract_valve_controller_keys.py ../../DeviceKeys/valve_controllers.txt $1 keys.h

# Vérifier que l'extraction s'est bien passée
if [ $? -ne 0 ]; then
    echo "Erreur: L'extraction des clés a échoué." >&2
    exit 1
fi

echo ""
echo "=== Compilation Arduino ==="
arduino-cli compile -v --fqbn arduino:avr:pro:cpu=8MHzatmega328 --build-path build

