// fault_guard.cpp - W16 (Thu 24 Dec): fault detection and a safe state.
//
// One sensor task reads the MPU6050 at 50 Hz. One output task prints 10 lines a second.
// The SAME sensor code runs in two output modes, switched with the key 'g':
//   NAIVE    - prints the latest sample, always labelled OK (what most first versions do)
//   GUARDED  - checks the sample's age, stuck values and all-zero reads; says STALE / FAULT
//              instead of printing a number it cannot vouch for
//
// Wiring: the MPU6050 as in W05 / W13 - SDA GPIO 8, SCL GPIO 9, 3V3, GND.
// The fault you make by hand: pull the SDA jumper out for ~10 s, then push it back.
//
// Keys (type in the monitor, no Enter needed):
//   g  NAIVE <-> GUARDED          f  freeze the sensor values on / off (a "stuck" sensor)
//   h  hang the sensor task once  H  hang it at every boot (a reboot loop)
//   c  clear the crash counter and restart
//
// Serial, 115200. Lines:
//   D,<n>,<ms>,<seq>,<age_ms>,<ax>,<ay>,<az>,<i2c_err>,<stuck>,<mode>,<state>,<why>
//       n       output line counter           ms      millis() when printed
//       seq     sample counter (repeats when no new sample arrived)
//       age_ms  ms since that sample was read  ax..az  g; empty when GUARDED is not OK
//       i2c_err failed reads so far           stuck   identical samples in a row
//       state   OK / STALE / FAULT            why     age / stuck / zero / (empty)
//   EVT,<ms>,<text>      something you did, or something the firmware decided
//   BOOT,...  IMU,...  SAFE,...   one-off status lines.  '#' lines are comments.
// scripts/fault_report.py reads the D, EVT and BOOT lines.

#include <Arduino.h>
#include <Wire.h>
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "esp_attr.h"

static const int PIN_SDA = 8;
static const int PIN_SCL = 9;
static const float LSB_PER_G = 4096.0f;        // ACCEL_CONFIG AFS_SEL = 2 -> +/-8 g

// ---- the design decisions: every number here is a choice you can defend or change ----
static const uint32_t SAMPLE_MS      = 20;     // 50 Hz sensor task
static const uint32_t PRINT_MS       = 100;    // 10 output lines a second
static const uint32_t STALE_MS       = 200;    // no fresh sample for this long -> STALE
static const uint32_t FAULT_AFTER_MS = 800;    // still bad this much later    -> FAULT (latched)
static const uint32_t RECOVER_MS     = 1000;   // FAULT clears only after this long clean
static const int      STUCK_N        = 25;     // identical raw samples in a row (0.5 s) -> stuck
static const uint32_t WDT_S          = 3;      // task watchdog timeout, seconds
static const uint32_t CRASH_LIMIT    = 3;      // this many crash resets in a row -> SAFE mode
static const uint32_t STABLE_MS      = 10000;  // up this long without a crash -> counter back to 0

// ---- survives a watchdog or panic reset, not a power cycle ----
#define RTC_MAGIC 0x57313624u
RTC_NOINIT_ATTR static uint32_t rtcMagic;
RTC_NOINIT_ATTR static uint32_t rtcCrashes;
RTC_NOINIT_ATTR static uint32_t rtcHangAtBoot;

struct Sample { uint32_t seq; uint32_t ms; int16_t raw[3]; int stuck; };
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
static Sample latest = { 0, 0, { 0, 0, 0 }, 0 };
static volatile uint32_t i2cErr = 0;
static volatile bool guarded = false;          // starts NAIVE: run 1 is the naive one
static volatile bool freezeOn = false;
static volatile bool hangReq = false;
static uint8_t imuAddr = 0x68;
static bool safeMode = false;
static esp_reset_reason_t bootReason;

static void evt(const char *text) { Serial.printf("EVT,%lu,%s\n", (unsigned long)millis(), text); }

static const char *reasonName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:   return "POWERON";
    case ESP_RST_EXT:       return "EXT";
    case ESP_RST_SW:        return "SW";
    case ESP_RST_PANIC:     return "PANIC";
    case ESP_RST_INT_WDT:   return "INT_WDT";
    case ESP_RST_TASK_WDT:  return "TASK_WDT";
    case ESP_RST_WDT:       return "WDT";
    case ESP_RST_DEEPSLEEP: return "DEEPSLEEP";
    case ESP_RST_BROWNOUT:  return "BROWNOUT";
    default:                return "OTHER";
  }
}
static bool isCrash(esp_reset_reason_t r) {
  return r == ESP_RST_PANIC || r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT ||
         r == ESP_RST_WDT || r == ESP_RST_BROWNOUT;
}

// ---- MPU6050, raw registers (as in W13) ----
static bool imuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(imuAddr); Wire.write(reg); Wire.write(val);
  return Wire.endTransmission() == 0;
}
static bool imuRead(uint8_t reg, uint8_t *buf, uint8_t n) {
  Wire.beginTransmission(imuAddr); Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)imuAddr, (int)n) != n) return false;
  for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}
static bool imuConfigure() {                   // also used to wake it again after a fault
  return imuWrite(0x6B, 0x00) && imuWrite(0x1C, 0x10);   // PWR_MGMT_1 wake; +/-8 g
}
static bool imuInit(uint8_t *who) {
  const uint8_t addrs[2] = { 0x68, 0x69 };
  for (int i = 0; i < 2; i++) {
    imuAddr = addrs[i];
    if (imuRead(0x75, who, 1) && imuConfigure()) return true;   // WHO_AM_I answered
  }
  imuAddr = 0x68;
  return false;
}

// ---- sensor task: read, count, never decide what the reading means ----
static void sensorTask(void *) {
  esp_task_wdt_add(NULL);                      // this task is now watched
  if (rtcHangAtBoot) hangReq = true;
  int16_t prev[3] = { 0, 0, 0 }, frozen[3] = { 0, 0, 0 };
  bool havePrev = false, wasFailing = false, frozenSet = false;
  int stuck = 0;
  uint32_t failRun = 0;
  TickType_t last = xTaskGetTickCount();
  for (;;) {
    if (hangReq) { for (;;) { } }              // a bug: spins forever, never feeds the watchdog
    uint8_t b[6];
    if (imuRead(0x3B, b, 6)) {                 // ACCEL_XOUT_H .. ACCEL_ZOUT_L
      if (wasFailing) { imuConfigure(); wasFailing = false; }
      failRun = 0;
      int16_t r[3];
      for (int k = 0; k < 3; k++) r[k] = (int16_t)((b[2 * k] << 8) | b[2 * k + 1]);
      if (freezeOn) {
        if (!frozenSet) { memcpy(frozen, r, sizeof r); frozenSet = true; }
        memcpy(r, frozen, sizeof r);           // the sensor "answers", always the same
      } else {
        frozenSet = false;
      }
      stuck = (havePrev && memcmp(r, prev, sizeof r) == 0) ? stuck + 1 : 0;
      memcpy(prev, r, sizeof r); havePrev = true;
      portENTER_CRITICAL(&mux);
      latest.seq++; latest.ms = millis(); memcpy(latest.raw, r, sizeof r); latest.stuck = stuck;
      portEXIT_CRITICAL(&mux);
    } else {
      i2cErr++; wasFailing = true;
      if (++failRun % 25 == 0) imuConfigure(); // every 0.5 s of failures, try to wake it
    }
    esp_task_wdt_reset();                      // "this task is still running" - not "the sensor is fine"
    vTaskDelayUntil(&last, pdMS_TO_TICKS(SAMPLE_MS));
  }
}

// ---- output task: the only place that decides what may be shown ----
enum State { ST_OK, ST_STALE, ST_FAULT };
static const char *stName(State s) { return s == ST_OK ? "OK" : (s == ST_STALE ? "STALE" : "FAULT"); }

static void outputTask(void *) {
  State st = ST_OK;
  uint32_t n = 0, badSince = 0, goodSince = 0;
  bool counterCleared = false;
  for (int i = 0; i < 25 && !latest.seq; i++) vTaskDelay(pdMS_TO_TICKS(20));   // first sample, or 0.5 s
  TickType_t last = xTaskGetTickCount();
  for (;;) {
    Sample s;
    portENTER_CRITICAL(&mux); s = latest; portEXIT_CRITICAL(&mux);
    uint32_t now = millis();
    uint32_t age = s.seq ? now - s.ms : now;   // no sample yet: as old as the device
    bool isStuck = s.stuck >= STUCK_N;
    bool isZero = s.seq && !s.raw[0] && !s.raw[1] && !s.raw[2];   // asleep or unpowered: gravity is never 0,0,0
    bool bad = age > STALE_MS || isStuck || isZero;
    const char *why = age > STALE_MS ? "age" : (isStuck ? "stuck" : (isZero ? "zero" : ""));

    if (bad) { if (!badSince) badSince = now; goodSince = 0; }
    else     { badSince = 0; if (!goodSince) goodSince = now; }
    State prevSt = st;
    if (st == ST_FAULT) { if (!bad && now - goodSince >= RECOVER_MS) st = ST_OK; }
    else if (bad)       st = (now - badSince >= FAULT_AFTER_MS) ? ST_FAULT : ST_STALE;
    else                st = ST_OK;
    if (guarded && st != prevSt) {
      char t[48]; snprintf(t, sizeof t, "state %s -> %s", stName(prevSt), stName(st)); evt(t);
    }

    bool show = !guarded || st == ST_OK;
    char ax[12] = "", ay[12] = "", az[12] = "";
    if (show) {
      snprintf(ax, sizeof ax, "%.3f", s.raw[0] / LSB_PER_G);
      snprintf(ay, sizeof ay, "%.3f", s.raw[1] / LSB_PER_G);
      snprintf(az, sizeof az, "%.3f", s.raw[2] / LSB_PER_G);
    }
    Serial.printf("D,%lu,%lu,%lu,%lu,%s,%s,%s,%lu,%d,%s,%s,%s\n",
                  (unsigned long)++n, (unsigned long)now, (unsigned long)s.seq, (unsigned long)age,
                  ax, ay, az, (unsigned long)i2cErr, s.stuck,
                  guarded ? "GUARDED" : "NAIVE",
                  guarded ? stName(st) : "OK",     // NAIVE always says OK - that is the point
                  guarded ? why : "");

    if (!counterCleared && now >= STABLE_MS) {
      counterCleared = true;
      if (rtcCrashes) { rtcCrashes = 0; evt("up 10 s without a crash: crash counter -> 0"); }
    }
    vTaskDelayUntil(&last, pdMS_TO_TICKS(PRINT_MS));
  }
}

void setup() {
  Serial.begin(115200);
  delay(2000);                                 // the board re-enumerates after upload; W03's rule
  bootReason = esp_reset_reason();
  if (rtcMagic != RTC_MAGIC || bootReason == ESP_RST_POWERON) {
    rtcMagic = RTC_MAGIC; rtcCrashes = 0; rtcHangAtBoot = 0;   // power-on: RTC memory is garbage
  }
  if (isCrash(bootReason)) rtcCrashes++;
  Serial.println("# fault_guard  W16 24 Dec  MPU6050 SDA 8 SCL 9");
  Serial.println("# keys: g naive/guarded  f freeze  h hang once  H hang every boot  c clear+restart");
  Serial.printf("BOOT,reason=%s,crashes=%lu,limit=%lu,wdt_s=%lu\n", reasonName(bootReason),
                (unsigned long)rtcCrashes, (unsigned long)CRASH_LIMIT, (unsigned long)WDT_S);

  if (rtcCrashes >= CRASH_LIMIT) {             // do not start the thing that keeps crashing
    safeMode = true;
    return;
  }
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
  uint8_t who = 0;
  if (imuInit(&who)) Serial.printf("IMU,addr=0x%02X,who=0x%02X\n", imuAddr, who);
  else               Serial.println("IMU,none");

  esp_task_wdt_init(WDT_S, true);              // already running (5 s); this sets 3 s, panic on
  xTaskCreatePinnedToCore(sensorTask, "sensor", 4096, NULL, 3, NULL, 1);
  xTaskCreatePinnedToCore(outputTask, "output", 4096, NULL, 2, NULL, 1);
}

void loop() {
  if (safeMode) {
    static uint32_t lastSafe = 0;
    if (millis() - lastSafe >= 1000) {
      lastSafe = millis();
      Serial.printf("SAFE,crashes=%lu,last=%s,sensor not started,press c to clear\n",
                    (unsigned long)rtcCrashes, reasonName(bootReason));
    }
  }
  while (Serial.available()) {
    char c = Serial.read();
    if (safeMode && c != 'c') continue;        // in SAFE mode only 'c' is accepted
    switch (c) {
      case 'g': guarded = !guarded; evt(guarded ? "mode GUARDED" : "mode NAIVE"); break;
      case 'f': freezeOn = !freezeOn; evt(freezeOn ? "freeze on" : "freeze off"); break;
      case 'h': evt("hang once"); delay(20); hangReq = true; break;
      case 'H': evt("hang at every boot"); rtcHangAtBoot = 1; delay(20); hangReq = true; break;
      case 'c': evt("clear and restart"); rtcCrashes = 0; rtcHangAtBoot = 0;
                Serial.flush(); delay(100); esp_restart(); break;
      default: break;
    }
  }
  delay(10);
}
