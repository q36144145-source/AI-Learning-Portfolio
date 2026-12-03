# AI_USAGE entry 2 — 第一個回答原文（不重問）

- 工具：Claude Opus 5.5（`claude-opus-5-5`），由 Claude Code 開一個全新、沒有對話脈絡的實例，不使用任何工具、不搜尋
- 時間：2026-12-03，Run C 之後
- 題目原文：
  > What is the deep-sleep current of the ESP32-S3?

---

From the ESP32-S3 datasheet (typical values at 3.3 V and 25 °C, chip only):

| Mode | Typical current |
|---|---|
| Deep-sleep, RTC memory and RTC peripherals powered on | about 8 µA |
| Deep-sleep, RTC memory on, RTC peripherals off (timer wake-up only) | about 7 µA |
| Power-off (CHIP_PU pulled low) | about 1 µA |
| Light-sleep (for comparison) | about 240 µA |

**A real dev board will draw much more.** These figures are for the bare chip. On a board like the ESP32-S3-DevKitC, the parts around the chip often draw tens of µA to several mA in deep sleep: the LDO regulator's quiescent current, the power LED, the USB-UART bridge, pull-up resistors, PSRAM and flash, and any attached sensors (such as an IMU) left powered. If you measure, say, 1 mA on a dev board, that's normal and doesn't mean deep sleep failed.

To get close to the datasheet number:
- Power the chip from a low-quiescent-current LDO.
- Remove the power LED or cut its trace.
- Disconnect USB, or don't rely on the on-board USB-UART bridge.
- Put external sensors into their own sleep mode, or switch off their power, before calling `esp_deep_sleep_start()`.
- Isolate unused GPIOs (for example with `rtc_gpio_isolate()`) so leakage through pull-ups doesn't add current.

These values are from memory of the datasheet, not checked against it just now. If you need exact numbers for a report, look up the "Current Consumption in Low-Power Modes" table in Espressif's latest ESP32-S3 datasheet, because the numbers can change slightly between revisions.
