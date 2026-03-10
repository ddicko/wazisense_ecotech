scripts d'autoconnexion à installer sur la wazigate:

- copier le /home/pi/scripts
- changer le port dans scripts/autossh
- générer les clé de la wazi, les mettre dans authorized_key sur le serveur, et réciprocquement.
- ajouter cette ligne au sudo crontab -e:
@reboot /home/pi/scripts/startup.sh
- sur le serveur, faire un fichier scripts/clean_connexion adapté avec le bon port, et
  aussi un fichier de connexion.
  