# Student Pack — Thursday 24 Dec 2026: When the Device Is Wrong

**Embedded Systems (BME 3301) · Thursday 24 Dec 2026, 09:10–12:00 · 醫技醫工館 5776**

Everything you run in class today is in this folder.

**`PREFLIGHT.md` is required before you come to class.** The firmware build must succeed at
home, and the MPU6050 must be wired as in W05 / W13. Nothing to `pip install`.

---

## What today is

| | | |
|---|---|---|
| Lecture | 09:10–09:40 | the professor: watchdogs, reset reasons, stale and stuck data, safe states |
| **Part A · Same sensor, two decisions** | 09:40–10:00 | the sensor unplugged and frozen, once in NAIVE mode and once in GUARDED mode; `fault_report.py` counts what was shown as OK while the data was bad |
| *break* | 10:00–10:10 | |
| **Part B · When the task stops** | 10:10–10:30 | a hung task, the watchdog, the reset reason, a reboot loop that ends in SAFE mode |
| **Sprint · Your own device** | 10:30–11:55 (break 11:00–11:10) | `FAULT_TABLE.md` for your Demo Day device: three faults, caused on the bench; one detection added and shown working |
| Wrap-up | 11:55–12:00 | |

## What is in here

```
README.md                  this file
PREFLIGHT.md               do this at home before class: the build must succeed
LAB_GUIDE.md               part by part. Work from this in class
RECORD_SHEET.md            fill in as you go: Part A, Part B
FAULT_TABLE.md             the sprint: copy into your team repo and fill in
platformio.ini             the W07 / W12 / W13 lines, plus one build flag
sketches\
  fault_guard.cpp          the lab firmware: one sensor task, one output task, two modes
scripts\
  fault_report.py          reads the monitor log; reports what was shown while the data was bad
  test_fault_report.py     17 cases with known answers (run it if you doubt the tool)
```

## Hardware

ESP32-S3-DevKitC-1, USB cable (COM socket), MPU6050 module, four jumpers:
**SDA → GPIO 8, SCL → GPIO 9, VCC → 3V3, GND → GND** — the W05 / W13 wiring.
In Part A you pull the **SDA** jumper out of the breadboard and push it back. Only SDA.

## What you hand in

- **Record sheet** (Parts A and B): uploaded to Moodle before you leave.
- **`FAULT_TABLE.md`** and the logs behind it: committed to your team repo before you leave.
