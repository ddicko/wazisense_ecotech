#!/usr/bin/bash
# Options SSH pour détecter rapidement les coupures
# ServerAliveInterval: envoie un ping toutes les 30 secondes
# ServerAliveCountMax: après 3 échecs (90s), considère la connexion morte
# ExitOnForwardFailure: quitte si le port forwarding échoue
AUTOSSH_DEBUG=1 autossh -M 0 -N \
    -o "ServerAliveInterval=30" \
    -o "ServerAliveCountMax=3" \
    -o "ExitOnForwardFailure=yes" \
    -o "StrictHostKeyChecking=no" \
    -R 20011:localhost:22 ubuntu@83.228.213.160 2>&1


