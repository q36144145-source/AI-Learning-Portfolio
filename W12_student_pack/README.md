# W12 Student Pack — Power, Energy and the Cost of Running

**Embedded Systems (BME 3301) · Week 12 · Thursday 3 Dec, 09:10–12:00 · 醫技醫工館 5776**

> **Where the monitor log actually is.** When the monitor starts it prints
> `--- Logging an output to <path>`. **Read that line** — it is the only answer that is right
> on every machine. On PlatformIO Core 6.2 and newer the path is
> `logs/device-monitor-YYMMDD-HHMMSS.log` inside your project; on older Core versions it is
> `platformio-device-monitor-*.log` in the project folder itself. Do not go hunting for a
> filename somebody told you; the monitor already told you.


Everything you run in class today is in this folder. You do not have to type any of it
from the slides — the files here are character-for-character identical to what is
projected.

**`PREFLIGHT.md` is required before you come to class.** About twenty minutes, needs
internet, needs the board. One of today's sketches pulls in the Wi-Fi and BLE stacks, and
the first build of those takes minutes. Pay that at home, once.

---

## What today is, and what it is not

Today you measure the **time structure** of a duty-cycled device — how long it works,
how long it sleeps, how long it is awake before your first line runs, how long a radio is
on before it has sent anything — with two clocks: the board's own, and a logic analyser
that does not share it.

Then you multiply those times by **currents**, and here is the honest part: **no
instrument in this room measures a current.** The current meters on the course's
purchase list have not been ordered. So every current in today's arithmetic is a number
you *quote* — from the chip's datasheet, with the table and the test condition written
next to it — and the week's closing question is what that does to the answer.

A budget made of measured times and quoted currents is still a budget. It is worth
exactly as much as its weaker column, and the tools in this pack are built to keep you
from forgetting which column that is.

## What is in here

```
platformio.ini              the same six lines as W07
sketches/
  w12_common.h              the workload, the two clocks, the marker pins, the report
                            format — and the four knobs. Included by all three sketches
  sketch_a_clock.cpp        the same work at 240 / 160 / 80 MHz, timed       (cycle 1)
  sketch_b_sleep.cpp        wake, work, sleep, repeat — three sleep modes     (cycle 2)
  sketch_c_radio.cpp        Wi-Fi scan window and BLE advertising window     (cycle 3)
scripts/
  report.py                 pulls one report out of a log, checks it adds up, and
                            refuses it — with the reason — when it does not
  budget.py                 your measured times x your sourced currents = hours,
                            always-on vs duty-cycled, plus the sensitivity line
currents_template.txt       the one file a current is allowed to enter through
LAB_GUIDE.md                run by run, at your own pace. Work from this in class
RECORD_SHEET.md             fill this in as you go. It is the deliverable
AI_USAGE_template.md        the two entries you owe in AI_USAGE.md
PREFLIGHT.md                do this before class
```

`report.py` and `budget.py` are **standard library only**. Nothing to `pip install`.

## The runs

Five builds, five runs. Rename each log as you finish it and put it in your repo under
`w12/`:

| Run | Sketch | Edit first (in `w12_common.h`) | Save log as |
|---|---|---|---|
| A | A · clock | — | `runA-clock.txt` |
| 1 | B · sleep | `SLEEP_MODE` → `0` | `run1-b-delay.txt` |
| 2 | B · sleep | `SLEEP_MODE` → `1` | `run2-b-light.txt` |
| 3 | B · sleep | `SLEEP_MODE` → `2` (the shipped value) | `run3-b-deep.txt` |
| C | C · radio | — | `runC-radio.txt` |

Sketch A takes about **four seconds** on the board after the 3-second start-up wait.
Each Sketch B run is `CYCLES` wakes of `SLEEP_MS` each — about **30 seconds** with the
shipped values, and **the deep-sleep run reboots the board five times**; leave it alone
until `=== END ===`. Sketch C is about **30 seconds**, most of it the Wi-Fi scans.

## What you produce today

| File | From |
|---|---|
| `runA-clock.txt`, `run1-b-delay.txt`, `run2-b-light.txt`, `run3-b-deep.txt`, `runC-radio.txt` | the five runs |
| `w12/currents.txt` | `currents_template.txt`, filled in with sources |
| `budget.py` output, pasted | run 3 + `currents.txt` + a capacity you state |
| `RECORD_SHEET.md` | filled in |
| `w12/AI_USAGE.md` entries | two of them |

Plus the Google Form before you leave.

## How your data gets off the board

Same as W07. `monitor_filters = log2file` in `platformio.ini` makes the Serial Monitor
write everything into a `logs/device-monitor-YYMMDD-HHMMSS.log` file in your
project folder while it displays. After each run, close the monitor, take the
**newest** log, rename it, and move it into `w12/`.

**Use the USB-C socket marked `COM`**, the one that goes through the CH343 bridge. The
bridge is powered from the cable, so it stays on the bus while the chip is in deep sleep,
and the monitor keeps logging through all five reboots of run 3.

`report.py` finds the `=== W12 REPORT ===` block and ignores everything else — the boot
messages the ROM prints at every deep-sleep wake are harmless. **If a log contains two
report blocks, `report.py` refuses to choose between them**; `--block 2` picks one if you
are certain.

## The two clocks

Every sketch has both, and the lab guide says which one each number came from:

- **`nowUs()`** — microseconds since boot from the 1 MHz system timer. It does not care
  what the CPU clock is, and it is compensated across light sleep. It **restarts at
  zero after deep sleep**, because deep sleep is a reboot.
- **`wallUs()`** — the system time, kept running by the **RTC slow clock**, which is the
  only clock on the board that survives deep sleep. It measures the deep-sleep gap. It
  cannot measure its own rate: the request *and* the gap are counted on the same clock.

That second sentence is why cycle 2 ends with the **analyser**. Its crystal is not the
board's.

## What the board can and cannot tell you about its own sleep

It can read back `esp_reset_reason()` — did this boot come out of deep sleep, or from
RST, or from an upload? — and `esp_sleep_get_wakeup_cause()` — was it the timer, or
something else? Sketch B prints both, and `report.py` **refuses** a deep-sleep block
whose last boot was not `DEEPSLEEP`, a light-sleep block where the chip **declined** to
sleep (`esp_light_sleep_start` returned an error), and any block where a wake was not
the timer. A sleep the code asked for and the chip did not take is not a sleep, and
nothing computed from it is a duty cycle.

## Units and conventions

Times are **microseconds** in every report, and you quote them in microseconds.
Duty cycle is **awake time as a percentage of the period**, and `report.py` prints two
for the deep-sleep run: as the app saw it, and including the boot overhead — because the
chip was awake during that overhead, at some current, before your code ran.

A current carries **its source**. `budget.py` refuses a row without one. A number
without a unit is not a measurement; a current without a condition is not a datasheet
value either — it is a different row of the same table.

## If you have a logic analyser

Three pins carry a marker: **GPIO4 awake**, **GPIO5 work**, **GPIO2 radio**. Register
writes, about 50 ns each, as in W07. GPIO4 is held LOW through deep sleep so the
analyser sees a clean trace: HIGH while the app runs, LOW while it sleeps — and the
rising-edge-to-rising-edge period on the analyser is the one number today that the
board's own clocks cannot vouch for.

One analyser per bench of three, as in W05. The capture is about two minutes each.
