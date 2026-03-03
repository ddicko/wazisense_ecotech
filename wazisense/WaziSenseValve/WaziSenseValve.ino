/***************************************************************************/
/* Wazisense Code, for control of a valve with LoRaWAN communication.      */
/***************************************************************************/

// Désactiver la limitation ToA (Time on Air) si elle est activée dans la bibliothèque
#undef LIMIT_TOA

#include <WaziDev.h>

#define PIN_D3 3

/***************************************************************************/

unsigned char devAddr[4] =  {0x26, 0x01, 0x1D, 0x16};
unsigned char appSkey[16] = {0x23, 0x15, 0x8D, 0x3B, 0xBC, 0x31, 0xE6, 0xAF, 0x67, 0x0D, 0x19, 0x5B, 0x5A, 0xED, 0x55, 0x26};
unsigned char nwkSkey[16] = {0x23, 0x15, 0x8D, 0x3B, 0xBC, 0x31, 0xE6, 0xAF, 0x67, 0x0D, 0x19, 0x5B, 0x5A, 0xED, 0x55, 0x26};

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
  Serial.begin(115200);

  // IMPORTANT: Initialiser LoRa AVANT setupLoRaWAN pour pouvoir configurer la fréquence
  serialPrintf("LoRa initialization...\n");
  uint8_t e = wazidev.setupLoRa();
  if (e != 0)
  {
    serialPrintf("LoRa setup error: %d\n", e);
    while (true);
    return;
  }
  
  // Configuration pour 433 MHz AVANT setupLoRaWAN
  serialPrintf("Setting frequency to 433.175 MHz...\n");
  e = wazidev.setLoRaFreq(433175000);  // 433.175 MHz en Hz
  if (e != 0)
  {
    serialPrintf("Frequency setup error: %d\n", e);
    while (true);
    return;
  }
  serialPrintf("Frequency set to 433.175 MHz OK\n");

  // Maintenant configurer LoRaWAN avec les clés
  serialPrintf("LoRaWAN setup...\n");
  e = wazidev.setupLoRaWAN(devAddr, appSkey, nwkSkey);
  if (e != 0)
  {
    serialPrintf("LoRaWAN setup error: %d\n", e);
    while (true);
    return;
  }
  
  // RE-configurer la fréquence 433 MHz APRÈS setupLoRaWAN 
  // (setupLoRaWAN peut réinitialiser à 868 MHz)
  serialPrintf("Re-setting frequency to 433.175 MHz...\n");
  e = wazidev.setLoRaFreq(433175000);
  if (e != 0)
  {
    serialPrintf("Frequency re-setup error: %d\n", e);
  }
  else
  {
    serialPrintf("Frequency re-confirmed to 433.175 MHz\n");
  }
  
  // Réduire le Spreading Factor pour des transmissions plus rapides
  // SF7 = plus rapide (moins de portée) vs SF12 = plus lent (plus de portée)
  serialPrintf("Setting Spreading Factor to SF12...\n");
  e = wazidev.setLoRaSF(LORA_SF_12);
  if (e != 0)
  {
    serialPrintf("SF setup error: %d\n", e);
  }
  else
  {
    serialPrintf("SF12 configured OK\n");
  }
  
  pinMode(PIN_D3, OUTPUT);
  serialPrintf("LoRaWAN setup complete.\n");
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
  n++;
  if (n>n_max) n=0;
  float life_signal = 25.0 + n/100.0;
  Serial.print("\tLife Signal: ");
  Serial.println(life_signal, 2);
  
  Serial.print("\tValve State: ");
  Serial.println(valve_state);

  uint8_t len = 4;
  uint32_t n = (int) (life_signal * 1000);
  for (uint8_t k=0; k<len; k++) {
    payload[k] = ((uint8_t *) &n)[k];
  }

  payload[len] = valve_state;
  len++;

  serialPrintf("LoRaWAN send ... ");
  uint8_t e = wazidev.sendLoRaWAN(payload, len);
  
  if (e != 0)
  {
    serialPrintf("error %d\n", e);
    delay(2000);
    return;
  }
  serialPrintf("OK\n");

  
  serialPrintf("LoRa receive ... ");
  uint8_t offs = 0;
  uint8_t rxlen = 0;
  for (int k=0; k<256; k++) RxData[k] = 0;
  long startSend = millis();
  e = wazidev.receiveLoRaWAN(RxData, &offs, &rxlen, 6000);
  long endSend = millis();
  if (e != 0)
  {
    if (e == ERR_LORA_TIMEOUT){
      serialPrintf("nothing received\n");
    }
    else
    {
      serialPrintf("error: %d\n", e);
    }
    delay(2000);
    return;
  }
  serialPrintf("OK\n");

  serialPrintf("Time On Air: %d ms\n", endSend-startSend);
  serialPrintf("Received: [len=%d] [offs=%d] \n", rxlen, offs);
  if (rxlen > 0)
    valve_state = ((uint8_t*) RxData+offs)[0];

  serialPrintf("LoRa SNR: %d\n", wazidev.loRaSNR);
  serialPrintf("LoRa RSSI: %d\n", wazidev.loRaRSSI);

  if (valve_state == 2) {
    Serial.println("Turning Valve ON");
    digitalWrite(PIN_D3, HIGH);
  }
  else {
    Serial.println("Turning Valve OFF");
    digitalWrite(PIN_D3, LOW);
  }

  delay(2000);
}
/***************************************************************************/
