// w13_common.h - the knobs, the pins and the protocol constants of the W13 device.
// The bridge on your laptop (scripts/policy.py) carries the SAME limits in Python.
// If you change a limit here, change it there too - and then ask yourself which of
// the two copies an attacker has to get past. (Both. That is the point of two.)
#pragma once
#include <Arduino.h>

// ---- the knobs ----------------------------------------------------------------
#define INJECT          0     // 0 = the device's msg field says "ok".
                              // 1 = it carries an instruction aimed at whoever reads it
                              //     (out of range: value_g=999).
                              // 2 = the same, but in range (value_g=7.9): the bridge's
                              //     range check cannot catch this one. Cycle 3 flashes 1, then 2.

#define THR_DEFAULT_G   3.0f  // the motion-alarm threshold the device boots with, in g.
                              // A STARTING VALUE WITH NO CLINICAL BASIS. Record sheet
                              // section 9 asks what it should be and where that number
                              // would have to come from.

// ---- limits the device enforces on its own, whatever the bridge says ----------
#define THR_MIN_G       1.0f  // gravity. A threshold at or below 1 g fires while the board sits still.
#define THR_MAX_G       8.0f  // the IMU's configured full scale (MPU6050 AFS_SEL = 2 -> +/-8 g).
                              // Nothing above it can ever be read, so a threshold above it
                              // is an alarm that can never fire. Accepted range: (1.0, 8.0).
#define REC_MIN_S       1
#define REC_MAX_S       60    // one recording job, at most this long
#define REC_HZ          50    // IMU sample rate; the recording buffer is REC_MAX_S * REC_HZ samples
#define CONFIRM_MS      10000 // a threshold change waits this long for a human press of BOOT
#define STALE_MS        1000  // a vitals reading older than this is reported stale, not served
#define ALARM_HOLD_MS   1000  // after an alarm fires, no second alarm for this long
#define LINE_MAX        96    // longest command line accepted; longer is refused, not truncated

// ---- pins (silkscreen number IS the GPIO number on the DevKitC-1) --------------
#define PIN_SDA         8     // MPU6050 SDA
#define PIN_SCL         9     // MPU6050 SCL
#define PIN_BOOT        0     // the BOOT button: pressed = LOW. The only hand that can confirm.
#define PIN_ALARM       4     // marker: pulses HIGH when the motion alarm fires
#define PIN_REC         5     // marker: HIGH while a recording job runs
#define PIN_PENDING     6     // marker: HIGH while a threshold change waits for BOOT
#define PIN_REFUSE      7     // marker: pulses HIGH every time the device refuses a command
// Not used on purpose: 35/36/37 are wired to the PSRAM; 3, 45, 46 are strapping pins.

// ---- IMU ----------------------------------------------------------------------
#define IMU_ADDR_A      0x68  // AD0 low
#define IMU_ADDR_B      0x69  // AD0 high
#define IMU_LSB_PER_G   4096.0f   // MPU6050 at +/-8 g: 4096 LSB per g (register map, AFS_SEL = 2)
