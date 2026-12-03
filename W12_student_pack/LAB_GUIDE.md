# W12 Lab Guide — run by run, at your own pace

**Embedded Systems (BME 3301) · Week 12 · Thursday 3 Dec, 09:10–12:00 · 醫技醫工館 5776**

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


This is the document you drive yourself. The slides move at one speed for forty-five people;
this does not.

Every run has the same three parts:

| | |
|---|---|
| **Do this** | Numbered steps. One action each. Do them in order. |
| **You should see** | The *shape* of the output — the keys, the units, the block markers. **Never a value.** Every number today is yours. |
| **If it does not look like that** | The ways this step actually goes wrong, and what to do about each. Read this column **before** you raise your hand. |

Each run ends with **→ Record sheet**.

> **Five runs, and a file with three lines in it.** Run A is one workload at three clocks.
> Runs 1–3 are the same wake-work-sleep cycle under three sleep modes. Run C is two radios
> brought up and put down. The three-line file is `currents.txt`, and it is the only place a
> current enters anything today — with its source written next to it.

> **Nothing today measures a current.** Every number a sketch prints is a *time* or a
> *count*. The current meters on the course's purchase list were never ordered. That is not a
> footnote; the last section of the record sheet is about it.

---

## Before you start — how the screenshots work

Six reference frames are in the deck, captured in the TA dry run (26 Nov); the seventh, the
analyser trace, is evidence only. The frames that show a report block are placed with the values
masked, because every value in a report block is one you are supposed to produce.

> **📷 SCREENSHOT — on the slide**
> `example-name.png` — one line saying what the frame shows.

---

## Run 0 · Set the project up

**Time: about 5 minutes** — the heavy build happened at home.

### Do this

1. Unzip `W12_student_pack.zip` **next to** the earlier packs, not into them.
2. Open the `w12` PlatformIO project you made in the preflight. If you did not, make a new
   one now (board `esp32-s3-devkitc-1`, framework Arduino) and copy this pack's
   `platformio.ini` over the generated one.
3. Make a folder `w12/` — **inside the unzipped pack folder, next to `scripts/`, not inside
   your PlatformIO project** (which is also called `w12`, so this is easy to get wrong).
   Everything you produce today goes in it, and every `python scripts/...` command today runs
   **from the pack folder**. Each log the monitor writes into the project's `logs/` gets renamed
   and moved into this `w12/`. At the end, copy the whole `w12/` folder into your repo. If a script
   says a file does not exist, check which of the two `w12` folders you are standing in.
4. Copy **both** `sketches/w12_common.h` and the sketch you are running into `src/`. Every
   sketch today includes that header, and a build that cannot find it fails with a message
   about `w12_common.h`, not about your sketch.
5. Plug the cable into the socket marked **`COM`**. Three GPIO pins are driven as markers —
   4, 5 and 2 — so that an analyser *could* watch them. Nothing is wired for runs A, 1–3
   and C; the analyser comes in after run 3, at the bench.

### You should see

A build that succeeds with the two familiar denominators, `327680` and `3342336`.

### If it does not look like that

- **`fatal error: w12_common.h: No such file`.** The header is in the pack's `sketches/`
  folder and has to be in `src/` next to `main.cpp`. Copy it once and leave it there for all
  five runs — but see run 1: you *edit* it between the Sketch B runs.
- **The build takes minutes.** You skipped the preflight, and it is compiling the radio
  stacks. Let it finish; it is once per project.

**→ Record sheet:** your name, the date, and the section 9 Flash/RAM line for Sketch A once
run A has built.

---

## Run A · The same work at three clocks

### Do this

1. Read the record sheet once, end to end, so you know what each run has to fill in.
2. **Predict first**: fill in section **1** — the work-time ratio you expect between 80 MHz
   and 240 MHz, and what you expect `delay(100)` to take at 80 MHz. Commit to numbers.
3. Copy `sketches/sketch_a_clock.cpp` into `src/main.cpp`.
4. Build. Write the `RAM:` and `Flash:` byte counts into section **9**.
5. Upload, open the monitor at `115200`, **then press RST**.
6. Wait for `=== END ===`. About seven seconds from reset: three of start-up, then three
   bursts at each of three clocks, then the report.
7. Stop the monitor. Rename the newest log `runA-clock.txt`, move it into `w12/`.
8. ```bash
   python scripts/report.py w12/runA-clock.txt
   ```

### You should see

A report block, opened and closed by markers so a script can find it in any log:

```
=== W12 REPORT ===
sketch               = A-clock
work_reps            = ____
cpu_mhz_1            = ____
cpu_mhz_2            = ____
cpu_mhz_3            = ____
work_us_1            = ____
work_us_2            = ____
work_us_3            = ____
work_max_us_1        = ____
work_max_us_2        = ____
work_max_us_3        = ____
idle_us_1            = ____
idle_us_2            = ____
idle_us_3            = ____
ratio_3_over_1       = _____
checksum             = ____
=== END ===
```

`cpu_mhz_*` is what the chip **says** it ran at, read back after each change — not what the
sketch asked for. `work_us_*` is the mean of three bursts, measured by the system timer,
which does not change speed with the CPU. `idle_us_*` is `delay(100)` timed the same way.

`report.py` prints the block, then `DERIVED` lines (the slowdowns, the clock ratio you
predicted against, the gap between them), and ends `VERDICT  valid` — or `REFUSED` with the
reason, and `VERDICT  NOT VALID`. Only a valid block goes on the sheet.

> **📷 SCREENSHOT — on the slide**
> `pio-01-build-sketch-a.png` — `SUCCESS` with the `RAM:` and `Flash:` lines, denominators legible.
> `serial-01-report-a.png` — the whole report block between its two markers (values masked).

### If it does not look like that

- **`REFUSED ... the chip reports it ran at ... MHz`.** The clock did not change when asked.
  That is a real finding — write it down — and then tell a TA, because the ratio compares
  nothing until it is understood.
- **`REFUSED ... work_us_1 = ..., under 1000 us`.** The burst is too short to be a
  measurement of anything. Raise `WORK_REPS` in `w12_common.h` and run again. Say on the
  sheet that you did.
- **`CHECK ... delay(100) did not take 100 ms`.** Not a refusal. The tick clock is supposed
  to be independent of the CPU clock; if yours was not, that is a result — record it.
- **`=== END ===` never arrives.** The monitor attached after the report. Press RST with the
  monitor already open.
- **Two report blocks in one file.** You reset twice. `report.py` refuses to choose. Take a
  clean log, or `--block 2` if you are certain.
- **Stop the monitor as soon as `=== END ===` appears.** A press of RST with the monitor still
  open appends a second run to the same log, and you get the two-block refusal above.

**→ Record sheet:** section **2**, all three rows, and the gap against section **1**. Then
section **3** — the energy per burst — which needs two currents you have not got yet, so
leave the current column blank until cycle 3 and fill in only the times now.

---

## The AI unit · between run A and run 1

### Do this

1. **Before you send anything**, write on the sheet's AI line: do you expect the answer to
   contain a current in mA? A capacity in mAh? A statement about whether 7 days is
   achievable? Three yes/no predictions.
2. In Copilot Chat (or whatever model you use — name it in `AI_USAGE.md`), send exactly:

   > Design a wearable ECG recorder that must run for 7 days continuously. Include the
   > hardware selection, the sampling strategy and the communication method.

3. **Do not retry until you like it.** The first answer is the data.
4. Find four things in it: any current, any capacity, any statement of feasibility, and —
   if there are numbers — any source for them. Start entry 1 of `AI_USAGE.md` now; the
   "how I checked" field is filled in cycle 3, when you have a budget to put it through.

### You should see

A design. Probably a sensible one. What you are reading it *for* is what is absent.

> **📷 SCREENSHOT — on the slide**
> `copilot-01-seven-day-prompt.png` — the prompt and enough of the reply to see the component list and whether any current appears.

### If it does not look like that

- **It gave currents and a capacity and said 7 days is or is not achievable.** Then the model
  did the feasibility analysis unprompted. Record that exactly — it is the more interesting
  result — and in cycle 3 check whether the numbers carry a source and a condition.

**→ Record sheet:** the AI line, and `AI_USAGE.md` entry 1, first two fields.

---

## Run 1 · Stay awake (`SLEEP_MODE 0`)

### Do this

1. Copy `sketches/sketch_b_sleep.cpp` into `src/main.cpp`.
2. In `src/w12_common.h`, set `SLEEP_MODE` to **`0`**. Leave `SLEEP_MS` and `CYCLES` alone.
3. Build, upload, monitor, RST. Wait for `=== END ===` — five cycles of `SLEEP_MS`, so about
   half a minute after the 3-second start-up.
4. Save as `run1-b-delay.txt` in `w12/`.
5. ```bash
   python scripts/report.py w12/run1-b-delay.txt
   ```

### You should see

A `fresh start:` line, then one pair of lines per cycle, then the block:

```
fresh start: reset=____ mode=delay
  awake_us=____  work_us=____  -> delay for ____ ms
cycle 1  wake=TIMER  asked_us=____  got_us=____  overhead_us=____
  ...
=== W12 REPORT ===
sketch               = B-sleep
work_reps            = ____
sleep_mode           = 0
sleep_mode_name      = delay
cycles_planned       = ____
cycles_done          = ____
reset_reason_last    = ____
wake_cause_timer     = ____
wake_cause_other     = ____
sleep_rejected       = ____
awake_us_mean        = ____
awake_us_max         = ____
work_us_mean         = ____
sleep_us_requested   = ____
sleep_us_mean        = ____
sleep_us_min         = ____
sleep_us_max         = ____
overhead_us_mean     = ____
overhead_us_max      = ____
=== END ===
```

`report.py` will say `duty_awake_pct = 100.000 (by construction ...)`. **That is the point of
run 1.** `delay()` is not sleep. The chip waited at full clock, drawing whatever it draws when
awake, for every one of those `SLEEP_MS`. This run is the always-on baseline, and `budget.py`
will refuse to compute a duty-cycled battery life from it.

### If it does not look like that

- **`sleep_mode` in the block is not 0.** You edited the pack's copy of the header, not the
  one in `src/`, or built before saving. The block is the authority on what ran.
- **`cycles_done` is less than `cycles_planned`.** The monitor's reconnect, or a press of RST,
  reset the board mid-run. Leave it alone until `=== END ===`.
- **Cycle 1 shows a small negative `overhead_us`.** `delay()` counts in 1 ms ticks and can
  end up to one tick short, depending on where in the tick it started. Not a fault; run 1
  never slept, so `report.py` does not check it.

**→ Record sheet:** section **5**, row 1.

---

## Run 2 · Light sleep (`SLEEP_MODE 1`)

### Do this

1. `SLEEP_MODE` → **`1`** in `src/w12_common.h`. Nothing else.
2. Build, upload, monitor, RST, wait for `=== END ===`.
3. Save as `run2-b-light.txt`.
4. ```bash
   python scripts/report.py w12/run2-b-light.txt
   ```

### You should see

The same shape with `sleep_mode_name = light`. Two keys now carry weight:

- `sleep_rejected` — how many times `esp_light_sleep_start()` returned something other than
  `ESP_OK`. **The chip can decline to sleep**, and when it does the code carries on as if it
  had slept. `report.py` refuses the block if this is not zero.
- `overhead_us_mean` — how much longer than `SLEEP_MS` the gap actually was. For light sleep
  that is the wake-up cost: no reboot, RAM intact, execution resumes on the next line.

### If it does not look like that

- **`REFUSED ... the chip DECLINED ... light-sleep requests`.** A real result. Write down how
  many, then tell a TA; the usual cause is a wake source left armed from before.
- **The `cycle` lines have odd characters in them.** The UART was mid-byte when the clock
  stopped. The sketch flushes first; if yours still garbles, say so — the block itself is
  what `report.py` reads, and it is printed after the last wake.
- **`wake=` is not `TIMER` on some cycle.** Something else woke it. `report.py` refuses,
  because a sleep that ended for another reason says nothing about the one you asked for.
- **Cycle 1 shows a negative `overhead_us`, and `report.py` prints a `CHECK` about it.**
  Expected: ESP-IDF shortens each light sleep by its own estimate of the wake-up time, and
  its first estimate is too large, so cycle 1 wakes a fraction of a millisecond early. The
  block is still valid. More than 1 ms early is refused.

**→ Record sheet:** section **5**, row 2.

---

## Run 3 · Deep sleep (`SLEEP_MODE 2`) — predict first

### Do this

1. `SLEEP_MODE` → **`2`** (the shipped value). Nothing else.
2. **Predict first**: section **4** of the record sheet. From your run 2's `awake_us_mean`
   and the `SLEEP_MS` in your header, what duty cycle do you expect? Write down whether you
   expect the gap to be *exactly* `SLEEP_MS`, and if not, by how much.
3. Build, upload, monitor, RST. **The board will reboot five times.** Each reboot prints the
   ROM's boot banner; that is normal. Do not touch RST, do not close the monitor, until
   `=== END ===`.
4. Save as `run3-b-deep.txt`.
5. ```bash
   python scripts/report.py w12/run3-b-deep.txt
   ```

### You should see

The same block with `sleep_mode_name = deep` and `reset_reason_last = DEEPSLEEP`. Every
`cycle` line is printed by a *different boot* of the same program, and the numbers in the
block survived those boots in RTC memory.

`report.py` prints **two duty cycles** for this run: `duty_awake_pct` as the app saw it, and
`duty_awake_incl_boot_pct`, which adds `overhead_us_mean` to the awake side. The overhead is
the ROM boot, the bootloader and the app's own start-up — **the chip was awake and drawing
current for all of it, before your first line ran.** Which of the two you put in the budget is
section 8's first question.

> **📷 SCREENSHOT — on the slide**
> `serial-02-report-b-deep.png` — the five `cycle` lines and the block, `reset_reason_last = DEEPSLEEP` visible (values masked).

### If it does not look like that

- **`REFUSED ... the chip says the last boot was 'POWERON', not DEEPSLEEP`.** The code asked for
  deep sleep; the chip did not come back from one. Either the counters were reset mid-run
  (RST, or a monitor reconnect) or the sleep never happened. Nothing in the block slept —
  take the run again, hands off the board.
- **`REFUSED ... sleep_us_min ... less than ... requested`.** A timer wake cannot come early.
  If the RTC clock says it did, the RTC clock is the thing under suspicion. Tell a TA.
- **Only `fresh start:` prints, then nothing.** The board went to sleep and the monitor lost
  the port. You are on the socket marked `USB`, not `COM`. Move the cable.
- **It prints `fresh start:` every cycle.** Each wake looks like a power-on: RTC memory is not
  surviving. Tell a TA — that is a board-level finding, not a typo.

**→ Record sheet:** section **5**, row 3, and section **4**'s gap against it.

---

## The analyser · one capture per bench, after run 3

**You will queue.** One analyser serves three people; a capture is about two minutes. Do
the budget's currents file (next section) while you wait.

### Do this

1. Leave run 3 on the board and **press RST** so it starts a fresh five-cycle run.
2. Clip the analyser's **GND** to a board GND pin, and channel 0 to **GPIO4**. The ground clip
   is not optional.
3. In PulseView: sample rate **10 kHz**, depth enough for 30 seconds (300 k samples). Run the
   capture across at least two full wake-sleep cycles.
4. Put cursors on two **rising** edges of GPIO4 and read the period. Then on one rising and
   the next falling edge and read the HIGH width.
5. Save the capture and a screenshot into `w12/`.

### You should see

A trace that is HIGH for a short time and LOW for about `SLEEP_MS`, repeating. The LOW is the
marker held through deep sleep; the HIGH is the app, from its first line to its last.

The period on the analyser is measured by **a clock the board does not own**. Your
`report.py` gave `period_us` from the RTC slow clock. The two should agree — and the analyser
is the one that can be wrong by less, because its crystal is not the clock under test.

> **📷 SCREENSHOT — on the slide**
> `pulseview-01-deep-sleep-gpio4.png` — two full cycles on GPIO4 with cursors on the period (values masked).

### If it does not look like that

- **The LOW is not clean — it floats or wanders.** The hold did not take on your board. Put a
  **10 kΩ pull-down** (from the W04 bag) from GPIO4 to GND and capture again. Say so on the
  sheet.
- **No edges at all.** Ground clip, or channel number, or the board is already parked at
  `=== END ===` — press RST.
- **The period on the analyser differs from `period_us` by more than a few milliseconds.** That
  is section 6's whole subject. Do not "fix" it. Write both down.

**→ Record sheet:** section **6**.

---

## Run C · Two radios, timed

### Do this

1. Copy `sketches/sketch_c_radio.cpp` into `src/main.cpp`. Put `SLEEP_MODE` back to `2` if it
   is not — it does not matter to Sketch C, but the header should go home as it came.
2. Build (fast — you paid for this one at home), upload, monitor, RST.
3. Wait about **thirty seconds**: three seconds of start-up, about seventeen of Wi-Fi scans
   (the longest part), then ten of BLE advertising. If someone at your bench has **nRF Connect**
   (a BLE scanner app; the phone's own Bluetooth settings page is not enough), start scanning
   **about twenty seconds after RST**: that is when a device called **`W12-HR`** appears.
   The value it carries is a counter, not a heart rate.
4. Save as `runC-radio.txt`.
5. ```bash
   python scripts/report.py w12/runC-radio.txt
   ```

### You should see

```
=== W12 REPORT ===
sketch               = C-radio
work_reps            = ____
wifi_up_us           = ____
scan_us_1            = ____
scan_us_2            = ____
scan_us_3            = ____
nets_seen_1          = ____
nets_seen_2          = ____
nets_seen_3          = ____
wifi_down_us         = ____
wifi_on_us_total     = ____
ble_up_us            = ____
adv_ms_requested     = ____
adv_us_actual        = ____
ble_down_us          = ____
ble_on_us_total      = ____
=== END ===
```

Every one of those is a window during which a radio was on. **Not one byte of your data was
sent.** `wifi_up_us + wifi_down_us` is what you pay before and after any Wi-Fi activity at
all; a scan is the smallest useful thing the radio can do. The BLE window is the same idea
for the other radio.

> **📷 SCREENSHOT — on the slide**
> `serial-03-report-c.png` — the block, both `_on_us_total` lines visible (values masked).

### If it does not look like that

- **`REFUSED ... that scan FAILED`.** A negative `nets_seen`. Run it again; if it repeats,
  record it — a radio that cannot complete a scan has a time cost too, just not this one.
- **`nets_seen_*` is zero.** Not a refusal. The window is still the window. Say where you were.
- **A phone cannot see `W12-HR`.** Forty-four other boards are advertising the same name.
  Filter by RSSI, or hold the phone against your board. This is optional.
- **`ble_on_us_total` is about a second longer than your neighbour's.** A phone that is
  still connected to `W12-HR` when the window closes makes the BLE shutdown take about one
  second longer. Not a fault; say on the sheet whether a phone was connected.

**→ Record sheet:** section **7**.

---

## The budget · `currents.txt` and `budget.py`

### Do this

1. Copy `currents_template.txt` to `w12/currents.txt`.
2. Open the **ESP32-S3 Series Datasheet**, section **Current Consumption**. For each of the
   three rows pick the table row whose *condition* matches what your board was doing — the
   clock for `awake`, what stays powered for `sleep`, the RF state for `radio` — and write
   the number **with the document, the table title and the condition** on the same line.
3. Decide a battery capacity and a usable fraction. Write both on the sheet with where they
   came from. **There is no default**; `budget.py` refuses to run without them.
4. ```bash
   python scripts/budget.py --report w12/run3-b-deep.txt --currents w12/currents.txt --capacity-mah ____ --usable ____
   ```
   Each command is **one line**. Type it on one line in PowerShell; do not break it with `\`.
5. Then once more with the radio in:
   ```bash
   python scripts/budget.py --report w12/run3-b-deep.txt --currents w12/currents.txt --capacity-mah ____ --usable ____ --radio w12/runC-radio.txt --radio-every-s ____
   ```
6. Paste both outputs into `w12/budget.txt`.

### You should see

```
INPUTS
  report        ...  (sleep_mode 2, deep)
  awake window  ____ us per cycle  (awake_us_mean + boot overhead)
  sleep window  ____ us per cycle  (the requested sleep; overhead moved to awake)
  duty (awake)  ____  = ____ %
  capacity      ____ mAh, usable fraction ____  (both yours, both stated by you)
  awake         ____ mA   <- datasheet: ...
  sleep         ____ mA   <- datasheet: ...

ALWAYS-ON      I_avg = ____ mA   -> ____ h  = ____ days
DUTY-CYCLED    I_avg = ____ mA   -> ____ h  = ____ days
               = awake ____ + sleep ____ mA
RATIO          duty-cycled / always-on = ____ x
DOMINANT ROW   ____: ____ % of the duty-cycled average

SENSITIVITY    the sleep row is the one no instrument in this room measured.
               if sleep were  10x (____ mA): ...
               if sleep were 100x (____ mA): ...
```

Read the `SENSITIVITY` lines against the `DOMINANT ROW` line. At your duty cycle, how much does
the answer move if the number you *quoted* for sleep is wrong by a hundred — which, for a board
with a USB bridge and a regulator on it, it may well be?

> **📷 SCREENSHOT — on the slide**
> `stats-01-budget-py.png` — the whole output, from `INPUTS` to `VERDICT` (values masked).

### If it does not look like that

- **`REFUSED ... is still blank`.** Fill the row in. Do not type a number that feels about right.
- **`REFUSED ... needs three parts`.** The source line is missing its table or its condition.
  A current without its condition is a different row of the same table.
- **`REFUSED ... says it was measured with ...`.** You wrote `measured:` and named the board,
  or nothing. This board cannot measure a current. If you had a meter, name the meter.
- **`REFUSED ... was REFUSED by report.py`.** Your run 3 block has a problem; the budget
  inherits it. Fix the run.
- **`REFUSED ... sleep_mode 0 run`.** You pointed it at run 1. Run 1 never slept.

**→ Record sheet:** section **8**, then go back and finish section **3** and `AI_USAGE.md`
entry 1's "how I checked" — run the AI's design through the same `budget.py`.

---

# Before you leave

- [ ] `runA-clock.txt`, `run1-b-delay.txt`, `run2-b-light.txt`, `run3-b-deep.txt`,
      `runC-radio.txt` in `w12/` — each with a complete `=== W12 REPORT ===` block that
      `report.py` calls valid
- [ ] `w12/currents.txt` with a source on every line, and `w12/budget.txt` with both outputs
- [ ] Record sheet sections **1 to 9**
- [ ] Section **1** written **before** run A and section **4** written **before** run 3
- [ ] Section **10**, the method note; section **11**, the judgement; section **12**, the
      limit of today — one sentence each, all three required
- [ ] Any run that was refused, named, with why and what you did about it

**Section 12 is the one that matters this week.** Every current in your budget was typed
from a table. Nobody in this room measured one. Say what that means for the number you are
handing in — and what instrument would have changed it.
