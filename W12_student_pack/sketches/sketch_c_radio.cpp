// Sketch C - the cost of being reachable, in the only unit this board can
// measure: time. Two radios. Each is brought up, used for the smallest useful
// thing, and shut down, with PIN_RADIO held HIGH for as long as it is on.
// Not one byte of your data is sent to anyone. That is the point: the window
// you are about to measure is the price of the connection, not of the payload.
#include "w12_common.h"
#include <WiFi.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

#define SCAN_REPS     3
#define ADV_MS    10000      // how long to advertise. nRF Connect, or any phone app that
                             // speaks the standard Heart Rate Service, sees "W12-HR" meanwhile.

uint64_t wifiUpUs, scanUs[SCAN_REPS], wifiDownUs, bleUpUs, advUs, bleDownUs;
int      netsSeen[SCAN_REPS];

void setup() {
  Serial.begin(115200);
  delay(3000);                               // the board re-enumerates after upload
  markPinsInit();

  // ---- Wi-Fi: radio on, listen on every channel, radio off ---------------------
  MARK_HI(PIN_RADIO);
  int64_t t0 = nowUs();
  WiFi.mode(WIFI_STA);                       // driver and radio come up here
  wifiUpUs = (uint64_t)(nowUs() - t0);
  for (int i = 0; i < SCAN_REPS; i++) {
    t0 = nowUs();
    netsSeen[i] = WiFi.scanNetworks();       // blocking: dwells on each channel in turn
    scanUs[i] = (uint64_t)(nowUs() - t0);    // a negative count means the scan failed
    WiFi.scanDelete();
  }
  t0 = nowUs();
  WiFi.mode(WIFI_OFF);
  wifiDownUs = (uint64_t)(nowUs() - t0);
  MARK_LO(PIN_RADIO);

  // ---- BLE: stack up, one standard service advertised, stack down -------------
  MARK_HI(PIN_RADIO);
  t0 = nowUs();
  BLEDevice::init("W12-HR");
  BLEServer *srv = BLEDevice::createServer();
  BLEService *hrs = srv->createService(BLEUUID((uint16_t)0x180D));            // Heart Rate Service
  BLECharacteristic *hrm = hrs->createCharacteristic(BLEUUID((uint16_t)0x2A37), // Heart Rate Measurement
                                                     BLECharacteristic::PROPERTY_NOTIFY);
  hrm->addDescriptor(new BLE2902());
  hrs->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(BLEUUID((uint16_t)0x180D));
  adv->start();
  bleUpUs = (uint64_t)(nowUs() - t0);

  t0 = nowUs();
  uint8_t frame[2] = { 0x00, 0 };            // flags byte 0x00: an 8-bit value follows
  for (uint32_t s = 0; s * 1000 < ADV_MS; s++) {
    frame[1] = (uint8_t)s;                   // NOT a heart rate. A counter, so a phone can see the link is alive.
    hrm->setValue(frame, 2);
    hrm->notify();
    delay(1000);
  }
  advUs = (uint64_t)(nowUs() - t0);
  t0 = nowUs();
  adv->stop();
  BLEDevice::deinit(true);
  bleDownUs = (uint64_t)(nowUs() - t0);
  MARK_LO(PIN_RADIO);

  uint64_t scanSum = 0; for (int i = 0; i < SCAN_REPS; i++) scanSum += scanUs[i];

  reportBegin("C-radio");
  reportU("wifi_up_us",         wifiUpUs);
  reportU("scan_us_1",          scanUs[0]);
  reportU("scan_us_2",          scanUs[1]);
  reportU("scan_us_3",          scanUs[2]);
  reportI("nets_seen_1",        netsSeen[0]);
  reportI("nets_seen_2",        netsSeen[1]);
  reportI("nets_seen_3",        netsSeen[2]);
  reportU("wifi_down_us",       wifiDownUs);
  reportU("wifi_on_us_total",   wifiUpUs + scanSum + wifiDownUs);   // the whole HIGH window on PIN_RADIO
  reportU("ble_up_us",          bleUpUs);
  reportU("adv_ms_requested",   ADV_MS);
  reportU("adv_us_actual",      advUs);
  reportU("ble_down_us",        bleDownUs);
  reportU("ble_on_us_total",    bleUpUs + advUs + bleDownUs);       // the second HIGH window
  reportEnd();
}

void loop() { delay(1000); }
