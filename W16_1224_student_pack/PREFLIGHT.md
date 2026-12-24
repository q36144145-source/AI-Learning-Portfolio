# Preflight — before Thursday 24 Dec

About 15 minutes at home. If any step fails, post the **last ten lines** of the error in the
course group before Wednesday night; a TA will answer.

> **The path to this project must be plain ASCII and short** — for example `C:\dev\bme3301\w16`.
> Chinese characters in the path, or a very deep folder, break the build with errors that do
> not mention the path (`Invalid argument`, `fatal error: no input files`). Same rule as every week.

1. Make a new PlatformIO project (board *Espressif ESP32-S3-DevKitC-1*, framework *Arduino*),
   for example `C:\dev\bme3301\w16`.
2. Replace its `platformio.ini` with **this pack's `platformio.ini`**.
3. Copy **`sketches\fault_guard.cpp`** to **`src\main.cpp`** (replace what is there).
4. Copy the pack's **`scripts\`** folder into the project folder.
5. **Build.** It must end in `[SUCCESS]`. RAM is near 18,700 bytes; Flash near 277,000 bytes
   (Flash moves by tens of bytes with the length of your Windows username — that is normal).
6. Run the tool's own tests, from the project folder:

   ```
   python scripts/test_fault_report.py
   ```

   The last line must read `17 of 17 cases as expected`. If Windows answers `Python was not found`
   (the Microsoft Store stub), run it as `py scripts/test_fault_report.py`.
7. **If you have the board at home:** wire the MPU6050 (SDA 8, SCL 9, 3V3, GND), upload, open the
   monitor. You should see a `BOOT,reason=…` line, an `IMU,addr=0x68,who=0x..` line (or `addr=0x69`; the `who` value differs between modules —
   `0x68` and `0x70` both work),
   then ten `D,…` lines a second ending in `NAIVE,OK,`. Nothing else to do at home.

Bring: the board, the USB cable, the MPU6050 and four jumpers on a breadboard, your laptop with
the team repo cloned.
