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

