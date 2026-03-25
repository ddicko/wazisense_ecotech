# Installation d'un nouveau capteur

## Connexion du capteur à la raspberry pi (la "raspberry pi d'Alan")

* Ouvrir le capot du capteur en dévissant les 4 vis.

* brancher le cable de communication:
    * Il y a deux alternatives:

        * La plupart des capteurs on un PCB de cette forme:
    
        ![PCB Capteur](img/pcb-capteur1.png)

        Là, il faudra brancher le cable sur le port en haut à droite de la photo, en prenant soin de brancher le GND du cable sur le GND du capteur.

        * le SW3L-LB a un PCB différent, de cette forme:

        Cette fois, il faut insérer l'adaptateur prévu à cet effet pour brancher le cable sur le port en haut au centre noté "UART". L'adaptateur est nécessaire car le port est constitué de pins mâles. Toujours en prenant soin de brancher le GND du cable sur le GND du capteur comme indiqué sur la photo.

        ![PCB Capteur SW3L-LB](img/pcb-capteur2.png)

## Reconfiguration du capteur
* Le capteur doit être allumé. Pour ce faire il faut cliquer longuement sur le bouton poussoir jusqu'à que la led clignote en vert. (Pour l'éteindre, on clique 5 fois, jusqu'à ce que la led passe au rouge)

* brancher l'USB sur la raspberry pi.

* se connecter à la raspberry pi.

```
ls /dev/tty*
```

Là, on doit voir le cable de comm sous la forme /dev/ttyUSB0 ou /dev/ttyUSB1
On suppose dans la suite que c'est /dev/ttyUSB0.

* Aller dans le répertoire ```sensors``` du dépot.

* S'il n'y a pas de répertoire ```venv```, ça veut dire que l'environnement virtuel de python n'est pas installé:
```
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```
Pour sortir de l'environnement virtuel : ```deactivate```

* Récupérer le mot de passe du capteur, normalement sur une étiquette sur la boite (Attention à ne pas mélanger les boites !...)

* Tapper la commande (sous environnement virtuel, indiqué dans le prompt):
```
python sensor_comm.py --password <PASSWORD> --port /dev/ttyUSB0 --reconfigure
``` 
Il arrive que la commande ne marche pas si la comm se passe mal. Dans ce cas, relancer la même commande.
A noter que la reconfiguration prend un certain temps (2mn).

* Pour vérifier la configuration:
```
python sensor_comm.py --password <PASSWORD> --port /dev/ttyUSB0 --check-config
```
Idem, la communication peut rater. Dans ce cas, recommencer.

* Pour régler la periode de transmission des infos du capteur, par exemple pour régler la période à 20 secondes:
```
python sensor_comm.py --password <PASSWORD> --port /dev/ttyUSB0 --set-transmission-period 20
```

Pour la suite il faut enregistrer les informations données par la commande, en particulier les différentes clés.

## Pour aller plus loin: Protocole de communication avec le capteur

En fait, les capteurs Dragino implémente un protocole complet série. 

La documentation est dispo ici: https://www.dragino.com/downloads/downloads/LGT_92/DRAGINO_LGT92_AT_Commands_v1.4.0.pdf

Il peut y avoir des spécificités pour certain capteurs documentées en ligne par Dragino.

Le principe est que le cable de comm permet de communiquer en série avec le capteur.

On peut lui envoyer des commandes et obtenir des infos. Par défaut, le capteur indique sur le port série à chaque fois qu'il transmet des données. 

Ainsi, si on écoute le port série (par exemple avec la commande screen ci-après), on verra les infos remonter. Ca peut être utile pour débugger, et aussi pour diagnostiquer un capteur. 

Une fois le cable branché, on peut communiquer de façon libre avec la commande ```screen``` par exemple, ou ```minicom```.
Par exemple en tapant:
```
screen /dev/ttyUSB0 9600
```
Attention, avec screen, quand ton tape dans le terminal, les caractères ne s'affichent pas, mais ils sont transmis. Cependant, tous les caractères reçus sont retranscrits dans le terminal.

* Pour sortir de screen: Ctrl+A + K

```minicom``` est plus complet, mais plus lourd.

## Définition du capteur dans Chirpstack

Une fois le capteur configuré, il faut configurer Chirpstack pour qu'il le considère.

Pour ce faire, on a besoin des informations fournies par la commande précédente en option ```--check-config```, on a besoin des différentes clés:
Elle ont pour forme typiquement:
```
< AT+DEUI=A8 40 41 41 AA 5F 99 51
< AT+APPEUI=A8 40 41 00 00 00 01 11
< AT+APPKEY=A0 C5 D3 5C 05 5E 6B 5C D1 57 B0 20 F4 12 32 E5
< AT+DADDR=005F9951
< AT+APPSKEY=18 F7 BE 75 8F 24 0D 26 36 2F E5 3A 66 3A F8 D2
< AT+NWKSKEY=64 31 5F 40 1E 99 31 9E 5D AD E0 38 0C A7 D4 26
```

Attention, ```AT+DEUI``` peut être affichée à la suite de la ligne précédente et de ce fait peut passe inaperçue.

On commence par créer une "application" dans Chirpstack (chaque capteur a sa propre application). On choisit un nom identifiant le capteur pour l'application. C'est la seule info à donner pour la création de l'application.

![Menu applications](img/chirpstack-application.png)

Une fois l'application créée, on lui ajoute un device (avec un nom proche du capteur aussi).

* Pour le Device EUI, on copie/colle le DEUI du capteur (voir plus haut)
* On active l'option "Disable frame-counter validation".
* On choisit le Device profile en fonction du type de capteur qu'on considère.

Ensuite dans la partie "Activation" de la création de device, on ajoute:
* le "Device address" avec la valeur de DADDR du capteur (voir plus haut)
* la "Network Session Key" avec la valeur de NWKSKEY du capteur (voir plus haut)
* la "Application Session key" avec la valeur de APPSKEY du capteur (voir plus haut).

![Device protocol keys](img/chirpstack-device-activation.png)

* Puis, on clique sur le bouton bleu "(Re)Activate device"
(A noter que le bouton peut être utilisé pour reset la communcation avec le capteur en cas de probème)

**A ce stade, on doit voir les données capteurs remonter dans l'onglet "LoRaWAN frames" et aussi dans "Events". On est proche du but**

## Connexion du device à un device de thingsboard

La dernière étape consiste à envoyer les données du capteur dans thingsboard.

On suppose que l'on dispose d'un device thingsboard prêt à recevoir les données du capteur.

* Sous Thingsboard, on selectionne le device considéré et on récupère le token identifiant, dans le style de par exemple ```dXe0cOROZXm6dOVAx1BA```, noté ```<THINGSBOARD TOKEN>``` ci-après:

![Thingsboard device token](img/thingsboard-device-token.png)

* On revient sous chirpstack. On selectionne l'application correspondante à notre capteur. Puis, on va dans l'onglet ```Integrations```.  Là, on clique sur le bouton ```+``` de ```HTTP://```. 

* On selectionne ```JSON``` pour ```Payload encoding```

* Ensuite, on ajoute la ligne suivante au champ ```Event endpoint URL(s)```: 
```
http://83.228.213.160:8081/api/v1/<THINGSBOARD TOKEN>/telemetry
```

**C'est prêt !!** dans thingsboard, on doit voir arriver les données du capteur dans la partie ```Latest Telemetry```.










