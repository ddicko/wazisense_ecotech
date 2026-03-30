# Utilisation de Chirpstack

Chirpstack est le back-office du système qui collecter les données venant de différentes gateway et les envoie à Thingsboard, le Front-End.

Chirpstack est un ensemble de processus exécutés sur le serveur d'Ecotech.

* adresse du serveur: `83.228.213.160`
* port de connexion à l'IHM de Chirpstack: 8080

Chirpstack est exécuté dans un docker, basé dans le répertoire ```/home/ubuntu/kernel/chirpstack``` du serveur.

Dans ce répertoire, le point d'entrée de la configuration est le fichier ```docker-compose.yml```. Il y a deux versions de ce fichier ```docker-compose.yml.433``` et ```docker-compose.yml.868``` correspondantes aux deux fréquences standards. C'est ```docker-compose.yml.433``` qui est utilisé au Mali (la fréquence 868MHz étant prohibée).

Plusieurs commandes sont disponibles:

* ```./system_log.sh``` qui encapsule la commande docker appropriée. Il s'agit d'afficher le log de chirpstack au fur et à mesure de l'exécution. On peut y voir notamment les messages provenant des gateway.

* ```./system_stop.sh``` pour stopper le système. Attention, quand le sytème est stoppé, les messages ne transitent plus et sont perdus.

* ```./system_restart.sh``` pour relancer le système lorsqu'il a été stoppé (par la commande précédente).

* le script ```./save-all-volumes.sh``` sert à faire un backup du système. On stoppe le système, puis on lance le backup, puis on relance le système.

* le script ```./restaure-all-volumes.sh``` permet de restaurer un backup, en prenant le dernier backup. Comme précédemment, il faut stopper le système avant d'exécuter cette opération.

* le répertoire ```configuration``` contient la configuration du système. Typiquement, pour installer chirpstack ailleurs (par exemple sur un autre serveur), on transportera ce répertoire (ainsi que le ```docker-compose.yml```)

