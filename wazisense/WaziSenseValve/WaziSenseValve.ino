/***************************************************************************/
/* Wazisense Code, for control of a valve with LoRaWAN communication.      */
/***************************************************************************/

// Mode DEBUG : mettre à 0 pour désactiver le Serial (pour fonctionnement sans FTDI)
#define DEBUG_MODE 1

// Intervalle en secondes entre les uplinks périodiques (0 pour désactiver)
#define PERIODIC_UPLINK 60 

// Jitter aléatoire en secondes pour éviter les collisions si plusieurs valves envoient périodiquement au même moment
#define ALEA_JITTER 20 

// Désactiver la limitation ToA (Time on Air) si elle est activée dans la bibliothèque
#undef LIMIT_TOA

#include <WaziDev.h>

#define PIN_D3 3

/***************************************************************************/

// clé extraites de DeviceKeys/valve_controllers.txt
#include "keys.h"

/***************************************************************************/

void printHex(uint8_t *buf, uint8_t len) {
  for (uint8_t i = 0; i < len; i++) {
    if (buf[i] < 0x10) Serial.print("0");  // padding zéro
    Serial.print(buf[i], HEX);
    Serial.print(" ");
  }
  Serial.println();
}

/***************************************************************************/

WaziDev wazidev;

/***************************************************************************/

void setup()
{
  // Délai de stabilisation au démarrage
  delay(1000);
  
#if DEBUG_MODE
  Serial.begin(115200);
  // Attendre max 2 secondes que le Serial soit prêt (ou continuer si pas de FTDI)
  unsigned long startTime = millis();
  while (!Serial && (millis() - startTime < 2000)) {
    ; // Attendre
  }
  serialPrintf("LoRa initialization...\r\n");
#endif

  // IMPORTANT: Initialiser LoRa AVANT setupLoRaWAN pour pouvoir configurer la fréquence
  uint8_t e = wazidev.setupLoRa();
  if (e != 0)
  {
#if DEBUG_MODE
    serialPrintf("LoRa setup error: %d\r\n", e);
#endif
    while (true);
    return;
  }
  
#if DEBUG_MODE
  serialPrintf("Setting frequency to 433.175 MHz...\r\n");
#endif
  
  // Configuration pour 433 MHz AVANT setupLoRaWAN
  e = wazidev.setLoRaFreq(433175000);  // 433.175 MHz en Hz
  if (e != 0)
  {
#if DEBUG_MODE
    serialPrintf("Frequency setup error: %d\r\n", e);
#endif
    while (true);
    return;
  }
  
#if DEBUG_MODE
  serialPrintf("Frequency set to 433.175 MHz OK\r\n");
  serialPrintf("LoRaWAN setup...\r\n");
#endif
  e = wazidev.setupLoRaWAN(devAddr, appSkey, nwkSkey);
  if (e != 0)
  {
#if DEBUG_MODE
    serialPrintf("LoRaWAN setup error: %d\r\n", e);
#endif
    while (true);
    return;
  }
  
  // RE-configurer la fréquence 433 MHz APRÈS setupLoRaWAN 
  // (setupLoRaWAN peut réinitialiser à 868 MHz)
#if DEBUG_MODE
  serialPrintf("Re-setting frequency to 433.175 MHz...\r\n");
#endif
  e = wazidev.setLoRaFreq(433175000);
  if (e != 0)
  {
#if DEBUG_MODE
    serialPrintf("Frequency re-setup error: %d\r\n", e);
#endif
  }
  else
  {
#if DEBUG_MODE
    serialPrintf("Frequency re-confirmed to 433.175 MHz\r\n");
#endif
  }
  
  // Réduire le Spreading Factor pour des transmissions plus rapides
  // SF7 = plus rapide (moins de portée) vs SF12 = plus lent (plus de portée)
#if DEBUG_MODE
  serialPrintf("Setting Spreading Factor to SF12...\r\n");
#endif
  e = wazidev.setLoRaSF(LORA_SF_12);
  if (e != 0)
  {
#if DEBUG_MODE
    serialPrintf("SF setup error: %d\r\n", e);
#endif
  }
  else
  {
#if DEBUG_MODE
    serialPrintf("SF12 configured OK\r\n");
#endif
  }
  
  pinMode(PIN_D3, OUTPUT);
#if DEBUG_MODE
  serialPrintf("LoRaWAN setup complete.\r\n");
#endif
}

/***************************************************************************/

char payload[255];
char RxData[256];

/***************************************************************************/

uint8_t valve_state = 0;


/***************************************************************************/

int n = 0;
int n_max = 100;

/***************************************************************************/

void loop(void)
{
  // Incrémenter le compteur pour simuler un signal de vie variable (25.0 à 26.0)
  n++;
  if (n>n_max) n=0;
  float life_signal = 25.0 + n/100.0;
  
#if DEBUG_MODE
  Serial.print("\tLife Signal: ");
  Serial.println(life_signal, 2);
  Serial.print("\tValve State: ");
  Serial.println(valve_state);
#endif

  uint32_t N = millis();
  uint32_t period = PERIODIC_UPLINK + N%ALEA_JITTER;

  // Préparer le payload : 4 octets pour life_signal (en millièmes) + 1 octet pour valve_state
  uint8_t len = 4;
  uint32_t n = (int) (life_signal * 1000);
  for (uint8_t k=0; k<len; k++) {
    payload[k] = ((uint8_t *) &n)[k];
  }
  payload[len] = valve_state;
  len++;

  // ====== UPLINK : Envoi des données vers ChirpStack ======
#if DEBUG_MODE
  serialPrintf("LoRaWAN send ... ");
#endif
  uint8_t e = wazidev.sendLoRaWAN(payload, len);
  
  if (e != 0)
  {
#if DEBUG_MODE
    serialPrintf("error %d\r\n", e);
#endif
    delay(period * 1000);
    return;
  }
#if DEBUG_MODE
  serialPrintf("OK\r\n");
  serialPrintf("LoRa receive ... ");
#endif

  // ====== DOWNLINK : Réception des commandes depuis ChirpStack ======
  // Attendre 6 secondes pour recevoir d'éventuelles commandes
  uint8_t offs = 0;
  uint8_t rxlen = 0;
  for (int k=0; k<256; k++) RxData[k] = 0;
  long startSend = millis();
  e = wazidev.receiveLoRaWAN(RxData, &offs, &rxlen, 6000);
  long endSend = millis();
  
  if (e != 0)
  {
    // Aucune donnée reçue ou erreur
    if (e == ERR_LORA_TIMEOUT){
#if DEBUG_MODE
      serialPrintf("nothing received\r\n");
#endif
    }
    else
    {
#if DEBUG_MODE
      serialPrintf("error: %d\r\n", e);
#endif
    }
    delay(period * 1000);
    return;
  }
  
  // Downlink reçu avec succès
#if DEBUG_MODE
  serialPrintf("OK\r\n");
  serialPrintf("Time On Air: %d ms\r\n", endSend-startSend);
  serialPrintf("Received: [len=%d] [offs=%d] \r\n", rxlen, offs);
#endif
  
  // Extraire la nouvelle valeur de valve_state depuis le payload reçu
  if (rxlen > 0)
    valve_state = ((uint8_t*) RxData+offs)[0];

#if DEBUG_MODE
  serialPrintf("LoRa SNR: %d\r\n", wazidev.loRaSNR);
  serialPrintf("LoRa RSSI: %d\r\n", wazidev.loRaRSSI);
#endif

  // ====== CONTRÔLE DE LA VANNE ======
  // Si valve_state == 2 : ouvrir la vanne (PIN_D3 HIGH)
  // Sinon : fermer la vanne (PIN_D3 LOW)
  if (valve_state == 2) {
#if DEBUG_MODE
    Serial.println("Turning Valve ON");
#endif
    digitalWrite(PIN_D3, HIGH);
  }
  else {
#if DEBUG_MODE
    Serial.println("Turning Valve OFF");
#endif
    digitalWrite(PIN_D3, LOW);
  }

  // Attendre 2 secondes avant le prochain cycle
  delay(period * 1000);
}
/***************************************************************************/
