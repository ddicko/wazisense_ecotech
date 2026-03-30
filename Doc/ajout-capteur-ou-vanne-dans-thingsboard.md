# Ajout de capteur ou de vanne dans thingsboard.

Les capteurs et les vannes sont des `device` de thingsboard.

La création d'un nouveau capteurs ou bien d'une vanne se fait en se basant sur un capteur (resp. une vanne) existante.

Néanmoins:

* On définit le type du capteur en indiquant le `Device Profile`

* On fixe l'attribut serveur `inactivityTimeout` pour déterminer le temps en _ms_ au bout duquel le device est déclaré inactif.

* Pour les capteurs, on définit les relations suivantes:
    * une relation de direction `From`, de type `Contains` vers l'asset correspondante au site (`Afrifarm`, `IPR` ou `UTG_Gambia`). 
    * une relation de direction `to`, de type `PropagateAlarms` également vers l'asset correspondante au site (voir précédemment).
    
    ![Ajout de relation dans thingsboard](img/thingsboard-relation.png)

* Pour les vannes, on définit les relations suivantes:
    * une relation de direction `From`, de type `GlobalParams` vers l'asset contenant les seuils d'humidité (`Afrifarm_moisture_threshold`, `UTG_moisture_threshold` ou `IPR_moisture_threshold` )
    * le cas échéant, une relation de direction `From`, de type `ValveControl` vers le device représentant le capteur d'humidité qui doit contrôler la vanne.
    * une relation de direction `to`, de type `PropagateAlarms` également vers l'asset correspondante au site (voir précédemment).
