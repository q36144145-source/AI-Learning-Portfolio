// w12_common.h - everything that must NOT differ between the three sketches.
// The only things under test today are (A) the clock, (B) the sleep mode and
// (C) the radio, so the workload, the marker pins, the two clocks and the
// report format are identical in A, B and C.
#pragma once
#include <Arduino.h>
#include <sys/time.h>
#include "esp_sleep.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "driver/gpio.h"

// ---- the knobs. These four lines are the only thing you edit today ----------
#define SLEEP_MODE     2        // Sketch B: 0 = stay awake (delay), 1 = light sleep, 2 = deep sleep
#define SLEEP_MS    5000        // Sketch B: how long each sleep is ASKED to last
#define CYCLES         5        // Sketch B: wake-sleep cycles before the report prints
#define WORK_REPS  20000        // A and B: how many passes of the workload per burst

// ---- the workload ------------------------------------------------------------
// W07's 8-tap integer FIR over W07's 25-point wave, WORK_REPS times. It stands in
// for "one inference" or "one block of filtering". How long it takes is NOT a
// constant in this file: it is measured, every run, by the two clocks below.
static const int16_t WAVE[25] = {
     0,   12,   28,   46,   60,   52,   30,    4,  -18,  -30,
  -120, 1800,  900, -400, -140,  -40,   10,   40,   70,   96,
   110,   92,   60,   30,   10 };

static inline int32_t fir8(int16_t x) {
  static int16_t z[8]; static uint8_t i = 0; static int32_t acc = 0;
  acc += x - z[i]; z[i] = x; i = (i + 1) & 7; return acc >> 3;
}

// Returns a checksum so the compiler cannot delete the work.
static uint32_t runWork() {
  uint32_t cs = 0;
  for (uint32_t r = 0; r < WORK_REPS; r++)
    for (uint8_t k = 0; k < 25; k++) cs += (uint32_t)fir8(WAVE[k]);
  return cs;
}

// ---- the two clocks ----------------------------------------------------------
// nowUs(): microseconds since this boot, from the 1 MHz system timer. It does not
//          change when the CPU clock changes, and it is compensated across LIGHT
//          sleep. It restarts from zero after DEEP sleep, which is a reboot.
// wallUs(): microseconds of system time, kept by the RTC slow clock. It SURVIVES
//          deep sleep, so it is the only clock on the board that can measure a
//          deep-sleep gap. Note what it cannot do: it cannot tell you whether the
//          RTC slow clock itself runs at the rate it claims. Only an instrument
//          with its own crystal can - that is what the analyser is for.
static inline int64_t nowUs()  { return esp_timer_get_time(); }
static inline int64_t wallUs() {
  struct timeval tv; gettimeofday(&tv, NULL);
  return (int64_t)tv.tv_sec * 1000000LL + tv.tv_usec;
}

// ---- logic-analyser markers --------------------------------------------------
// Register writes, as in W03 Sketch D and W07: about 50 ns, so they do not change
// what you are measuring. On this board the silkscreen number IS the GPIO number.
#define PIN_AWAKE    4   // high from the first line of setup() to the last line before sleep
#define PIN_WORK     5   // high while the workload runs. 5, not 3: GPIO3 is a strapping pin
#define PIN_RADIO    2   // high while the radio is on (Sketch C)
#define MARK_HI(p)   REG_WRITE(GPIO_OUT_W1TS_REG, 1u << (p))
#define MARK_LO(p)   REG_WRITE(GPIO_OUT_W1TC_REG, 1u << (p))

static inline void markPinsInit() {
  pinMode(PIN_AWAKE, OUTPUT); pinMode(PIN_WORK, OUTPUT); pinMode(PIN_RADIO, OUTPUT);
  MARK_LO(PIN_AWAKE); MARK_LO(PIN_WORK); MARK_LO(PIN_RADIO);
}

// ---- names for the two things the chip can tell you about its last sleep ------
static const char *resetName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:   return "POWERON";
    case ESP_RST_SW:        return "SW";
    case ESP_RST_PANIC:     return "PANIC";
    case ESP_RST_INT_WDT:   return "INT_WDT";
    case ESP_RST_TASK_WDT:  return "TASK_WDT";
    case ESP_RST_WDT:       return "WDT";
    case ESP_RST_DEEPSLEEP: return "DEEPSLEEP";
    case ESP_RST_BROWNOUT:  return "BROWNOUT";
    case ESP_RST_SDIO:      return "SDIO";
    case ESP_RST_EXT:       return "EXT";
    default:                return "UNKNOWN";
  }
}
static const char *wakeName(esp_sleep_wakeup_cause_t c) {
  switch (c) {
    case ESP_SLEEP_WAKEUP_UNDEFINED: return "NONE";      // this boot was not a wake from sleep
    case ESP_SLEEP_WAKEUP_TIMER:     return "TIMER";
    case ESP_SLEEP_WAKEUP_EXT0:      return "EXT0";
    case ESP_SLEEP_WAKEUP_EXT1:      return "EXT1";
    case ESP_SLEEP_WAKEUP_TOUCHPAD:  return "TOUCH";
    case ESP_SLEEP_WAKEUP_ULP:       return "ULP";
    case ESP_SLEEP_WAKEUP_GPIO:      return "GPIO";
    case ESP_SLEEP_WAKEUP_UART:      return "UART";
    default:                         return "OTHER";
  }
}

// ---- one report format for all three sketches, so one script reads all of them -
// Every key is a time the board measured, a count the board kept, or a constant
// read back out of this header. There is NO current anywhere in a report: the
// board has no way to measure one, and it will not print a number it did not get.
static void reportBegin(const char *sketch) {
  Serial.println();
  Serial.println("=== W12 REPORT ===");
  Serial.printf("sketch               = %s\n", sketch);
  Serial.printf("work_reps            = %u\n", (unsigned)WORK_REPS);
}
static void reportU(const char *k, uint64_t v) { Serial.printf("%-20s = %llu\n", k, (unsigned long long)v); }
static void reportI(const char *k, int64_t v)  { Serial.printf("%-20s = %lld\n", k, (long long)v); }
static void reportS(const char *k, const char *v) { Serial.printf("%-20s = %s\n", k, v); }
static void reportF(const char *k, double v)   { Serial.printf("%-20s = %.3f\n", k, v); }
static void reportEnd() {
  Serial.println("=== END ===");
  Serial.flush();
}
