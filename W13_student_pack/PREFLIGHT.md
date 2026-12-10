# PREFLIGHT — required before Thursday 10 Dec

> ## Where you put this folder can break the build
>
> **The path to your project must contain only plain ASCII — no Chinese characters — and must
> not be very deep.** Two real failures, both found by TAs on real machines:
>
> - **Chinese anywhere in the path.** The compiler writes a temporary file, cannot open it, and
>   stops with `Invalid argument` followed by `fatal error: no input files`. Nothing in the
>   message mentions the path. A folder like `下載\嵌入式系統\` is enough to cause it.
> - **A very deep path.** Windows limits a path to about 260 characters. Past that the build
>   fails with `No such file or directory` on files it just created.
>
> **Put your project somewhere short and English**, for example `C:\dev\bme3301\w06`.
> If you hit either error, move the folder before you change anything else — the code is fine.


**Fifteen minutes. Needs internet once, needs your board.** Do it on the laptop you are
bringing to class — and do it **this weekend**, because HW6 is due Wednesday night and
you do not want both on the same evening.

One thing to install, one sketch to build and flash, one script to run without the board,
one with it.

**Come to class with all five boxes ticked.**

- [ ] 1 · `pyserial` is installed (`python -c "import serial"` prints nothing)
- [ ] 2 · A `w13` project exists, **builds `w13_device.cpp`**, and you wrote down RAM and Flash
- [ ] 3 · The monitor showed `W13 READY ... imu=1` (or `imu=0`, if the IMU is not wired yet — say which)
- [ ] 4 · `client.py --port sim list` prints four tools (no board involved)
- [ ] 5 · `client.py --port auto call get_vitals` prints `result  ok ...` with the monitor **closed**

---

## 1 · Install pyserial

```bash
python -m pip install pyserial
python -c "import serial; print(serial.__version__)"
```

That is the only package this week. The bridge opens the serial port with it; everything
else in `scripts/` is the standard library. `python --version` must be **3.8 or newer**,
which you settled in W03.

## 2 · Build and flash the device

Make a **new** PlatformIO project (do not reuse W12's), board `esp32-s3-devkitc-1`,
framework Arduino. Then:

1. Copy this pack's `platformio.ini` over the generated one.
2. Copy **`sketches/w13_common.h`** into `src/`.
3. Copy **`sketches/w13_device.cpp`** into `src/` and rename it `main.cpp`.

Build. You want `SUCCESS` and the two familiar denominators, `327680` and `3342336`.
**Write down the `RAM:` and `Flash:` byte counts** — the record sheet compares them
against the linker's output on my machine, and RAM should match to the byte.

Then wire the IMU if you have not already — four wires, GY-521 module to board:

| MPU6050 | Board |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO 8 |
| SCL | GPIO 9 |

The GY-521 module carries its own I2C pull-ups; nothing else is needed. Upload, open the
Serial Monitor at `115200`, and look for one line:

```
W13 READY inject=0 thr_g=3.000 imu=1 who=0x68 addr=0x68 rec_max_s=60 confirm_ms=10000
```

`imu=1` means the sensor answered. `who=` is its WHO_AM_I register; `0x68` is a genuine
MPU6050, anything else is a compatible part and is fine — write down what yours says. If
it says `imu=0`, check the four wires; if it still says 0, bring the 4.7 kΩ resistors from
your kit on Thursday (two of them, SDA and SCL to 3V3) and tell a TA. **Everything else
in the preflight works with `imu=0`.**

Type `PING` into the monitor and press Enter. You should get `OK PONG`. Type `THR 999`
and you should get `ERR THR_RANGE 999.000 not in (1.0,8.0): ...`. That is the device
refusing on its own, before any Python exists.

**Now close the monitor.** The next step needs the port.

## 3 · The client, without the board

From the pack folder (the one with `scripts/` in it):

```bash
python scripts/client.py --port sim list
```

`sim` is an in-process stand-in for the device: same protocol, same refusals, no sensors.
You should see a `server` line and four tools with their `inputSchema`. If Python
complains about `policy`, you are not in the pack folder.

## 4 · The client, with the board

Monitor closed, board on the **COM** socket:

```bash
python scripts/client.py --port auto call get_vitals
```

`--port auto` looks for exactly one CH34x serial port. You should see `[bridge] device:
W13 READY ...`, then `result  ok {...}` with `acc_g`, `temp_c`, `age_ms` in it. Two
things go wrong here more than anything else:

- **`cannot open ... Is the Serial Monitor still open?`** — it is. Close it.
- **`--port auto needs exactly one CH34x port; found 0`** — the cable is charge-only, or
  it is in the `USB` socket instead of `COM`.

**Do not write the numbers from this run onto anything.** Thursday's log starts fresh,
in order, with the record sheet in front of you.

## 5 · Read `policy.py` once

Open `scripts/policy.py` and read `check()` — about forty lines, most of them comments.
Three rules are blank, marked `(write it here)`. **Do not write them tonight.** Thursday
starts by attacking the bridge *without* them, and that only teaches something if you
have not already filled them in.

---

## Optional: run the attack against the simulator

```bash
python scripts/attack.py --port sim --stage 0
```

It will say `BOUNDARY OPEN`. That is correct for tonight. Look at the `layer` column and
ask yourself which rows the device had to catch for itself.

## If you get stuck

Post in the course channel with **your OS, the command you ran, and the complete error
message.** Somebody else has the same problem and will be glad you asked.
