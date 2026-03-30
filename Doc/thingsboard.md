# Utilisation de Thingsboard

Thingsboard est la front-end du système. On y définit les utilisateurs finaux, les dashboards, l'analyse des données, etc.

Thingsboard est exécuté dans un docker, basé dans le répertoire ```/home/ubuntu/kernel/thingsboard``` du serveur. Le docker est défini dans le fichier `docker-compose.yml`. Pour installer le système ailleurs, on se sert notamment de ce fichier.

* `system_restart.sh` permet de relancer le système.

* `system_stop.sh` permet de stopper le système.

* `system_log.sh` permet de faire défiler les logs au fur et à mesure de l'exécution.

* `save-thingsboard-cold.sh` sauvegarde l'état du système. Il faut stopper le système avant.

* `restaure-thingsboard-cold.sh` restaure le système après une sauvegarde. 

* `restaure-licence.sh` restaure le mécanisme de vérification de licence du système. 


Les rules chains permettent de faire des traitements complexes sur le flot de données. Pour la documentation de la technologie, voir e.g. [Documentation](https://thingsboard.io/docs/user-guide/rule-engine-2-0/overview).

Les rules chains sont les suivantes:

* `Root Rule Chain`: c'est le point d'entrée de la rule-chain, le pendant du main.

* `InactivityCheck` se charge de la génération des alarmes en cas d'inactivité des capteurs / vannes.

* `threshold_alarms` gère les différents seuils en dehors de l'humidité qui a un traitement spécial (voir ci-après) du fait du pilotage des vannes.

* `humidity_thresholds`: filtrage des données d'humidité pour déclancher les alarmes et le cas échéant envoyer des ordres aux vannes.

* `Moisture Threshold Mngt` gère la mise à jour des dashboard lorsqu'on modifie un seuil d'humidité dans le dashboard regroupant les différents seuils d'humidité.

* `update valve` se charge d'envoyer les ordres d'ouverture et de fermeture aux vannes. 
_A noter:_ Lorsqu'on ajoute une nouvelle vannes, il faut ajouter une ligne à cette rule chain. voir documentation d'installation de vanne: (https://github.com/ddicko/wazisense_ecotech/blob/OL/Doc/valve_install.md)


