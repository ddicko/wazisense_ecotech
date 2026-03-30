# Installation des valves

## Manipulation Electrique

* Avant de mettre sous tension le boitier, il faut régler le régulateur de voltage sur 9V pour la sortie. Pour ce faire, il faut débrancher le cable d'alimentation rouge de la wazisence pour ne pas risquer de l'endommager avec une tension trop forte avant le réglage.
Une fois la tension convenablement réglée sur 9V, on peut rebrancher le cable d'alimentation sur la wazisense.

* [ATTENTION] Pour ne pas risquer d'endommager le cable de communication, on branchera soit le cable de communication, soit l'alimentation générale, mais pas les deux en même temps.

## Flashage de la wazisence

* Pour cette partie, on coupe l'alimentation générale du boitier.

* On branche le cable de communication (avec la carte rouge USD/FTDI) sur la wazisense, en respectant le sens. D'une façon générale, il faut que les GND correspondent.

* De l'autre côté, le cable de comm doit être branché sur la raspberry (de "Alan") sur l'un des port USB.

* Se connecter dans un terminal sur la raspberry.

* tapper la commande
```
ls /dev/tty*
```
Le cable de communication doit apparaitre sur /dev/ttyUSB0 ou /dev/ttyUSB1.

* Dans la suite le répertoir wazisense_ecotech fait référence au dépôt, cloné sur la raspberry pi.

* Editer le fichier wazisense_ecotech/DeviceKeys/valve_controllers.txt

Le fichier comporte une entrée par valve. Il s'agit des clés de connexion pour que la valve se connecte à l'ensemble du système. Chaque entrée est de la forme:
```
Valve10:

DEUI: 3f7495b13c4aaa67

-- to_include --
unsigned char devAddr[4] =  {0x26, 0x01, 0x1D, 0x1F};
unsigned char appSkey[16] = {0x23, 0x15, 0x8D, 0x3B, 0xBC, 0x31, 0xE6, 0xAF, 0x67, 0x0D, 0x19, 0x5B, 0x5A, 0xED, 0x55, 0x2F};
unsigned char nwkSkey[16] = {0x23, 0x15, 0x8D, 0x3B, 0xBC, 0x31, 0xE6, 0xAF, 0x67, 0x0D, 0x19, 0x5B, 0x5A, 0xED, 0x55, 0x2F};
-- // --
```
Elle comporte le DEUI, le Device Address, l'application session key et la network session key. Ces informations seront importante pour connecter la valve à Chipstack.

* Ajouter une nouvelle entrée pour la nouvelle vanne. 
    * Pour ce faire, on choisit un nouvel identifiant, par exemple ```Valve11``` (mais le format est libre)
    * puis, on recopie, et on incrémente les clé.
* La nouvelle entrée pourrait ressembler à cela:
    ```
    Valve11:

    DEUI: 3f7495b13c4aaa68

    -- to_include --
    unsigned char devAddr[4] =  {0x26, 0x01, 0x1D, 0x20};
    unsigned char appSkey[16] = {0x23, 0x15, 0x8D, 0x3B, 0xBC, 0x31, 0xE6, 0xAF, 0x67, 0x0D, 0x19, 0x5B, 0x5A, 0xED, 0x55, 0x30};
    unsigned char nwkSkey[16] = {0x23, 0x15, 0x8D, 0x3B, 0xBC, 0x31, 0xE6, 0xAF, 0x67, 0x0D, 0x19, 0x5B, 0x5A, 0xED, 0x55, 0x30};
    -- // --
    ```
En fait, cela represente le même type d'information que l'on a utilisé pour les capteurs. Ici, cela correspondrait à 
```
DEUI: 3f7495b13c4aaa68
Dev Addr: 26011D20
App Session Key: 23158D3BBC31E6AF670D195B5AED5530
Network Session Key: 23158D3BBC31E6AF670D195B5AED5530
```
Ce sont ces dernière valeurs qu'il faudra copier/coller dans chirpstack pour l'activation du device correspondant à la valve.
A noter que l'on prend la même valeur pour Network Session Key et Application Session Key.

* Une fois la nouvelle clé prête, on peut flasher la wazisense: Aller dans le répertoire wazisense_ecotech/wazisense/WaziSenseValve du dépôt. Puis exécuter les commandes suivantes:
```
./build.sh /dev/ttyUSB0
./flash.sh /dev/ttyUSB0
```
Ici on a considéré que le cable de comm est enregistré sous /dev/ttyUSB0.

**La wazisense est flashée, c'est prêt !**

* Attention, le build utilise la suite arduino-cli pour utiliser l'architecture arduino en ligne de commande. Elle est déjà installée sur la raspberry pi (de "Alan"). Pour l'installer ailleurs:

```
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | sh
sudo mv bin/arduino-cli /usr/local/bin/
arduino-cli config init
arduino-cli core update-index
arduino-cli core install arduino:avr
```
Par ailleurs, on utilise également des bibliothèques spécifiques à wazisense. Elle sont dispo dans le dépôt dans le répertoire ```Resources```. Attention, ces bibliothèque ne sont pas tout à fait les officielles. En effet, on a corrigé un bug dans le fichier libraries/WaziDev/src/local_lorawan.cpp ligne 25: il convient de déclarer Frame_Counter_Up en uint32_t et non en uint16_t sans quoi, la valve peut rester muette après quelques jours en raison d'un dépassement de compteur (constaté lorsque les wazisense étaient configurée pour émettre toute les 5 secondes.).

Pour une nouvelle installation, on copie ces bibliothèques à la racine du compte utilisateur.

* A noter que la wazisense emet des informations de débug sur son port série, donc sur /dev/ttyUSB0. Pour les lires:
```
screen /dev/ttyUSB0 115200
```
(pour plus d'information sur la commande ```screen```, voir ```sensor_install.md```).

# Installation de la nouvelle valve sous chipstack

L'installation sous chirpstack se fait exactement comme l'installation d'un nouveau capteur. Voir ```sensor_install.md```

# Installation sous thingsboard.

Dans thingsboard:

* Il faut un device équivalent aux devices existants.
* Il faut également amender la rule-chain ```update-valves```

![Rule Chain - Valve](img/rule-chain-valve1.png)

Il convient d'insérer une nouvelle ligne similaire à la suivante, on peut utiliser un copier/coller:

![Rule Chain - Valve](img/rule-chain-valve2.png)

* Dans le premier noeud (jaune), il faut indiquer le nom du device thingsboard correspondant.

* Dans le noeud ```flush the queue``` (orange), on adapte la ligne:
```
http://83.228.213.160:8090/api/devices/<DEUI>/queue
``` 

où <DEUI> est le DEUI comme défini précédemment.

* dans le noeud ```script``` (bleu), remplacer les 2 DEUI comme précédemment.

* Enfin, dans le noeud ```MQTT Externe```, adapter la ligne:

```
application/<Chirpstack-Application-ID>/device/<DEUI>/command/down
```

où on trouve <Chirpstack-Application-ID> dans chirpstack, en selectionnant l'application correspondante (contenant le device considéré), l'application ID est indiqué sur la partie haute de la fenetre.

![Id d'application dans chirpstack](img/id-application-chirpstack.png)
    
