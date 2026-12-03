# PREFLIGHT — required before Thursday 3 Dec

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


> **Where the monitor log actually is.** When the monitor starts it prints
> `--- Logging an output to <path>`. **Read that line** — it is the only answer that is right
> on every machine. On PlatformIO Core 6.2 and newer the path is
> `logs/device-monitor-YYMMDD-HHMMSS.log` inside your project; on older Core versions it is
> `platformio-device-monitor-*.log` in the project folder itself. Do not go hunting for a
> filename somebody told you; the monitor already told you.


**Twenty minutes. Needs internet and needs your board.** Do it at home, on the laptop
you are bringing to class.

Nothing new has to be installed: deep sleep, the RTC clock, Wi-Fi and BLE all ship inside
the Arduino framework you already have, and this week's two scripts are standard library
only. So why a preflight?

**Because Sketch C pulls in the Wi-Fi and BLE stacks, and the first build of those
compiles a lot of code.** On a fresh project it takes minutes, not seconds. Every build
after it, in the same project, takes a few seconds. If forty-five people pay that at
11:15 we lose cycle 3. Pay it tonight, once.

**Come to class with all five boxes ticked.**

- [ ] 1 · A `w12` project exists and **builds Sketch C** (the heavy one)
- [ ] 2 · The same project builds and **uploads Sketch A**, and the monitor catches the report
- [ ] 3 · A `.log` file still appears
- [ ] 4 · `report.py` runs on that log and ends `VERDICT  valid`
- [ ] 5 · You have found the ESP32-S3 datasheet's **Current Consumption** section (no number to write down yet)

---

## 1 · Build Sketch C once, tonight

Make a **new** PlatformIO project (do not reuse W07's — you want a clean `src/`), board
`esp32-s3-devkitc-1`, framework Arduino. Then:

1. Copy this pack's `platformio.ini` over the generated one.
2. Copy **`sketches/w12_common.h`** into `src/`.
3. Copy **`sketches/sketch_c_radio.cpp`** into `src/` and rename it `main.cpp`.

Press Build. Go and make tea. You want `SUCCESS` and the two familiar lines with the
denominators `327680` and `3342336`; Sketch C's Flash figure is much larger than
anything you have built so far, because two radio stacks are in it. **Do not upload
Sketch C tonight** — it advertises a BLE service, and the classroom is where that gets
looked at.

> Both files go in `src/`. `w12_common.h` is included as `"w12_common.h"` with quotes,
> so it has to sit next to `main.cpp`. If you get `w12_common.h: No such file or
> directory`, that is the whole problem.

## 2 · Build and upload Sketch A, and watch it finish

Replace `src/main.cpp` with **`sketches/sketch_a_clock.cpp`** (renamed `main.cpp`). Build
— a few seconds now — then Upload, open the Serial Monitor at `115200`, and leave it
alone for about ten seconds. The sketch waits 3 seconds, runs the workload at three CPU
clocks, and prints a block that starts `=== W12 REPORT ===` and ends `=== END ===`.

- [ ] **Did you see the `=== W12 REPORT ===` line?** If the monitor attached too late and
      you only caught the tail, that is the thing to tell a TA about — not Thursday morning.
- [ ] **Did it stop?** It prints the report once and goes quiet.

**Write down the `RAM:` and `Flash:` byte counts for Sketch A.** The record sheet compares
them against the linker's output on my machine; RAM should match to the byte.

**Do not write the numbers in that report into your record sheet.** Tonight's run is a
smoke test. The measurements that count are taken in the room, in order, with the
record sheet in front of you — and with a prediction written down first.

## 3 · The `.log` file still appears

Same mechanism as W07. With `monitor_filters = log2file`, closing the monitor should
leave a `logs/device-monitor-YYMMDD-HHMMSS.log` in your project folder. Open it and
confirm the report text is in there.

> **If the `.log` does not appear:** the fallback is `pio device monitor --raw >
> runA-clock.txt` from the terminal, `Ctrl+C` when it stops. Tell a TA.

## 4 · `report.py` reads it

Copy the newest file from your project's `logs/` folder into the **pack folder** (where
`scripts/` is — the script is not in your PlatformIO project, and the log is not in the
pack). Then, from the pack folder:

```bash
python scripts/report.py "device-monitor-*.log"
```

It should print the key/value list, some `DERIVED` lines, and end with `VERDICT  valid`.
If it says `REFUSED`, read the reason: *no block* means step 2 did not really succeed —
go back; *matches 2 files* means you have more than one log in the folder — name the one
you mean.

`python --version` needs to be **3.8 or newer**, which you settled in W03.

## 5 · Find the datasheet section. Do not write a number down yet.

Open the **ESP32-S3 Series Datasheet** from Espressif (the current version is 2.2 at the
time of writing) and find the section titled **Current Consumption**. Read its three
tables' *row labels and conditions* — what clock, what is powered, what the RF is doing —
and nothing else yet. On Thursday you will choose rows, and the choosing is the exercise.
A number copied tonight without its condition is the thing cycle 3 is built to catch.

---

## Optional: the analyser, if your bench holds one

Same PulseView install as W05 — nothing new. Three pins carry markers on Thursday:
**GPIO4 awake, GPIO5 work, GPIO2 radio**. The one capture that matters is GPIO4 through a
deep-sleep run, at a **slow** sample rate (10 kHz is plenty) and a depth that holds
thirty seconds. Set that up on the capture laptop tonight if you can; it saves the bench
two minutes on Thursday.

**The session works completely without it.** Every required number comes from the
board's own clocks. The analyser is cycle 2's second opinion, not the measurement.

## If you get stuck

Post in the course channel with **your OS, the command you ran, and the complete error
message.** Somebody else has the same problem and will be glad you asked.
