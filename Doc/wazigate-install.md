# Installation Wazigate

## Installation générique

Suivre le tuto générique d'installation décrit ici:
```
https://lab.waziup.io/resources/waziup-e-v/wazigate/docs/
```

Les grandes lignes (tout est détaillé dans le lien précédent):
* Flasher l'image ISO sur la carte SD (le "disque dur" de la raspberry pi)
    * télécharger l'image ISO ici: https://www.waziup.org/iot-edge-platform/#wazigate
      (choisir WaziGate_V3.0.1.zip)

* Configurer l'accès réseau de la wazigate:
    * à la mise en route la wazigate commence par ouvrir un hotspot wifi
    * s'y connecter et configurer le réseau wifi
    * aux prochaines mise en route, la wazigate cherchera à se connecter à ce wifi
    * mais c'est mieux de la cabler à un routeur directement.

## Installation spécifique

Une fois que la wazigate est installée et connectée au réseau.
* repérer son adresse IP 
* se connecter via ssh (login: pi / loragateway)
* à la connection, la wazigate lance automatique le soft de configuration (wazi-config)
* quitter le soft (naviger avec la touche tab jusqu'à <exit>)
* il faut modifier le fichier de configuration suivant 
``` 
/var/lib/wazigate/apps/waziup.wazigate-lora/forwarders/single_chan_pkt_fwd/global_conf.json
```

Il doit avoir la forme suivante:
```
{
	"SX127X_conf": {
		"lorawan_public": true,
		"antenna_gain": 0,
		"antenna_gain_desc": "antenna gain, in dBi",
        "desc": "Lora MAC, 125kHz, SF12, 433.175 MHz",
        "bandwidth": 125000,
        "spread_factor": 12,
        "freq": 433175000
	},
	"gateway_conf": {
		"gateway_ID": "AA55A00000000001",
		"servers": [ {
		    "server_address": "83.228.213.160",
			"serv_port_up": 1700,
			"serv_port_down": 1700,
			"serv_enabled": true
		} ]
	}
}
```

* Il faut modifier "gateway_ID" pour mettre une nouvelle ID pour la wazigate, différente de toutes celle existante.
On peut checker les gateways existantes et leur ID dans chirpstack (voir photo d'écran plus bas)

* le fichier contient les données de connexion au serveur chirpstack, à ne pas modifier.

* les données "bandwidth", "spread_factor" et "freq" definissent la fréquence de connexion et le SF factor ("spread_factor"). 
    * pour la fréquence ("freq"), on peut choisir parmis les 3 canaux suivants:
        * 433175000 Hz
        * 433375000 Hz
        * 433575000 Hz

      **Attention:** Les capteurs doivent être configuré avec la même fréquence.
      Parmi ces valeurs, 433175000 Hz est la valeur de base (utilisée dans Afrifarm et UTG). Les autres valeurs n'ont pas été testées, mais sont néanmoins présentes dans les fichiers de configuration de la version de chirpstack installée dans la wazigate (non utilisée).
    
    * "bandwidth" n'a pas besoin d'être modifié.  
    
    * **Attention:** La valeur 12 pour ce dernier est opérationnelle, mais les autres (7,8, ...) ne fonctionnent pas bien au dire du constructeur.

    * Option: mettre à jour le champs "desc" de documentation avec les valeurs choisies.


    ![chirpstack/gateway](img/chirpstack-gateways.png)

* La dernière étape consiste à ajouter la nouvelle wazigate dans chirpstack, pour ce faire, utiliser le bouton ```add gateway``` dans chirstack (voir photo d'écran plus haut) et renseigner l'ID choisi pour la nouvelle gateway.

* redémarrer la wazigate.

## Tester si tout es ok

Il faut vérifier que le signal transite bien du capteur jusqu'à chirstack.

* Il faut un capteur configuré avec la bonne fréquence.

* Regarder dans le log de chirpstack si le signal arrive:
    * se connecter au serveur ecotech (```ssh ubuntu@83.228.213.160```)
    * ```cd kernel/chirpstack```
    * ```docker compose logs -f```` (Ctrl-C pour sortir)

    Là, on doit voir (au bout d'un moment, il faut attendre que le capteur emette), un message du type:

    ```
    :gateway::backend::mqtt: Message received from gateway region_id="eu433" topic=eu433/gateway/aa55a00000000002/event/up qos=AtMostOnce json=false
    ```

    qui indique qu'un message remonte jusqu'à chirpstack. 

    **Il faut bien contrôler qu'il vient de la bonne gateway avec le bon ID. En effet, on a les messages d'Afrifarm et de UTG aussi.**

    Si un tel message arrive, ça veut dire que les messages transitent bien du capteur vers chirpstack via la wazigate, c'est bon !
    Après, il faut ajouter l'application / device dans chirpstack pour voir le capteur dans l'interface de chirpstack.


* Sinon ... Regarder si le signal émis par le capteur arrive bien sur la wazigate:

    Pour faire ça:
    
    * se connecter sur la wazigate, dans wazi-config. Si on est déjà dans un terminal de la wazigate, lancer:
    ```
    sudo wazi-config
    ```
    On obtient cet écran (en fait l'écran d'accueil de la wazigate):

    ![chirpstack/gateway](img/wazi-config.png)

    * choisir ```5 Monitor the Containers (Advance) ```
    * puis ```waziup.wazigate-lora.forwarders``` (Crtl-C + Enter pour sortir)

    Un message de capteur donne lieu à un message du type:
    ```
    [     ] rx: LoRaWAN Unconfirmed Data Up: 433.17 MHz, SF12 BW125 CR4/5, Mote 191D0126, FCnt 59147, Data: QBkdASYA5wsB0z6rt4X4t9Ry
    [     ] received 1 packets, pushing to upstream ...
    [     ] (-> 83.228.213.160:1700) PushData: Token: 2EF8, Gateway ID: AA55A00000000002, 1 rx packets
    ```

    Si un tel message arrive, ça veut dire que la wazigate voit bien le capteur.




# Option: Installation du tunnel inversé de connexion ssh

Les manipulations suivantes permettent de mettre en place le tunnel de connexion ssh inversé, nécessaire pour se connecter à distance à la wazigate (quelque soit sa connexion internet).

* Se connecter serveur, dans le répertoire scripts.
    * regarder tous les fichiers de type connect-*.sh. Il s'agit des scripts pour se connecter au differentes wazigates. Il sont de type ```ssh -p <PORT> pi@localhost```.
    Choisir une valeur de port non utilisée (en incrémentant la dernière par exemple), ce sera la nouvelle valeur du port de connexion. La valeur de port est juste après le ```-p``` du ssh. Typiquement un peu plus de 20000 (valeur tout à fait arbitraire) 
    * faire une copie de connect-wazigate-afrifarm.sh en changeant le nom et en mettant la nouvelle valeur du port dans la commande ```ssh -p```
    * faire une copie de clean-connection-wazigate1.sh en incrémentant le numéro et mettre la bonne valeur du port ligne 4. Verifier que le nouveau numéro n'est pas utilisé (en regardant tous les fichiers de type clean-connection-wazigate*.sh)
    * chmod a+x sur les deux nouveaux fichiers.

* sur la wazigate, copier le répertoire Misc/scripts du dépot dans /home/pi/scripts (à partir d'un clone du dépôt par exemple, ou un zip du répertoire.)
    
    * changer le port dans scripts/autossh pour la nouvelle valeur du port
    * modifier clean-connection-on-server.sh pour mettre le bon nom de fichier de clean-connexion (créé précédemment sur le serveur) 
    * pour finir, pour que le script se lance au démarrage: lancer la commande
    ```
    sudo crontab -e
    ```
    ajouter cette ligne à la fin: @reboot /home/pi/scripts/startup.sh

    Cela permet de lancer le script au démarrage de la wazigate.

* Pour finir, générer les clé de la wazi (avec ssh-keygen), les mettre dans authorized_key sur le serveur, et réciproquement, mettre la clé publique du serveur dans authorized_key de la wazigate.

* C'est prêt ! Il faut relancer la wazigate, puis, pour s'y connecter, il suffit de se connecter au serveur et de lancer la commande scripts/connect* nouvellement créée.



