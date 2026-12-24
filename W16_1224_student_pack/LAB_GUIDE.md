# Lab Guide — Thursday 24 Dec 2026

**Embedded Systems (BME 3301) · 09:10–12:00 · 醫技醫工館 5776**

> **Path rule, as every week:** the project path must be plain ASCII and short
> (`C:\dev\bme3301\w16`). Chinese characters or a deep folder break the build with messages
> that never mention the path.

> **Where the monitor log is.** When the monitor starts it prints
> `--- Logging an output to <path>`. Read that line; it is the right answer on every machine.

Every block has three parts: **Do this** (numbered, one action each), **You should see** (the
*shape* of the output — no value in this guide is a measurement), and **If it does not look
like that** (read it before you raise your hand). Each part ends with **→ Record sheet**.

---

## Part A · Same sensor, two decisions (09:40–10:00)

The sensor task is identical in both modes. Only the output task's decision changes: NAIVE
prints whatever the latest sample is and calls it OK; GUARDED checks how old the sample is
and whether it is stuck.

### A1 · Start

**Do this**
1. MPU6050 wired: SDA → 8, SCL → 9, VCC → 3V3, GND → GND. Board flat on the table.
2. `src\main.cpp` = `sketches\fault_guard.cpp` (preflight). Upload. Open the monitor.

**You should see**
```
# fault_guard  W16 24 Dec  MPU6050 SDA 8 SCL 9
# keys: g naive/guarded  f freeze  h hang once  H hang every boot  c clear+restart
BOOT,reason=…,crashes=0,limit=3,wdt_s=3
IMU,addr=0x68,who=0x..
D,1,…,NAIVE,OK,
D,2,…,NAIVE,OK,
```
Ten D lines a second. The `seq` column (fourth) climbs by about 5 per line (50 Hz sensor, 10 Hz output).

**If it does not look like that**
- `IMU,none` — the module did not answer at 0x68 or 0x69. Check the four jumpers, then press RST.
  With `IMU,none` the D lines still come, and NAIVE still says OK: note that, it is today's lesson early.
- Nothing at all for two seconds after upload — normal: the sketch waits 2 s for the port to come back.

### A2 · NAIVE run

**Do this** — keep the monitor open the whole time; the log is the evidence.
1. Leave the board untouched for **20 s**.
2. **Pull the SDA jumper** out of the breadboard. Count **10 s**. Push it back.
3. Wait **5 s**. Press **`f`** (freeze on). Wait **5 s**. Press **`f`** again (freeze off). Wait 5 s.

**You should see** while SDA is out: the `seq` column **stops climbing**, `age_ms` grows,
`i2c_err` climbs — and the line still ends in `NAIVE,OK,` with the same three numbers. During the
freeze, `seq` climbs but `ax ay az` do not move and `stuck` grows. Still `OK`.

**If it does not look like that**
- `seq` keeps climbing with SDA out — you pulled SCL, VCC or nothing. Pull **SDA**.
- After pushing SDA back the values stay at 0.000 — the module lost power (you moved VCC too).
  The firmware re-wakes it, usually within a second; if not, press RST and do A2 again.

### A3 · GUARDED run

**Do this**
1. Press **`g`**. A line `EVT,…,mode GUARDED` appears; D lines now end in `GUARDED,…`.
2. Same three steps as A2: 20 s untouched · SDA out 10 s, back · 5 s · `f` 5 s `f` · 5 s.

**You should see** an `EVT,…,state OK -> STALE`, then `state STALE -> FAULT`, and while not OK the
`ax ay az` fields are **empty** — the device refuses to print a number it cannot vouch for. After
SDA goes back, FAULT stays for about a second more before `state FAULT -> OK`.
A `why` of `zero` means the module answered with 0, 0, 0 — it lost power: VCC was moved, not SDA.

### A4 · The report

**Do this**
1. Close the monitor (the port can be held by one program only).
2. From the project folder:
   ```
   python scripts/fault_report.py <the log path the monitor printed>
   ```

**You should see** a `-- NAIVE` block and a `-- GUARDED` block, each with an episode for the
unplugged sensor (`no fresh sample`) and one for the freeze (`stuck values`), and a summary:
```
== summary: lines shown as OK while the data was bad ==
   NAIVE    … of … bad lines
   GUARDED  … of … bad lines
```

**If it does not look like that**
- `REFUSED: … UTF-16` — the log was saved through PowerShell 5.1 `Tee-Object` or `>`. Use the
  log the monitor wrote itself, or re-save it with `| Out-File -Encoding utf8`.
- `REFUSED: only N D lines` — you opened a log from an earlier, shorter monitor session. Use the
  newest file in `logs\`.
- An episode in the first 20 s of a run (board untouched) — a **false alarm**. Keep it; it goes
  on the record sheet.

**→ Record sheet, Part A**

---

## Part B · When the task stops (10:10–10:30)

A watchdog does not check the sensor. It checks that a task is still running. Part B makes the
sensor task stop.

### B1 · One hang

**Do this**
1. Open the monitor (a new log starts).
2. Press **`h`**.

**You should see** `EVT,…,hang once`, then **about three seconds of nothing**, then the ESP-IDF
panic text naming the task that stopped feeding the watchdog, a backtrace, the reboot, and:
```
BOOT,reason=…,crashes=1,limit=3,wdt_s=3
```
About eight seconds after the `BOOT` line (ten seconds after the reset): `EVT,…,up 10 s without a crash: crash counter -> 0`.

**If it does not look like that**
- A line about the core dump partition at boot (`core dump … not found` or similar) may appear —
  harmless: the default partition table has no core-dump partition. Ignore it.
- The reset reason is not the one the lecture led you to expect — write down **exactly** what it
  says. That line is the evidence; the slide is not.

### B2 · A reboot loop

**Do this**
1. Wait until B1's `crash counter -> 0` line has appeared — pressed earlier, the loop starts from
   `crashes=1` and you count two BOOT lines, not three. Then press **`H`** (capital: hang at **every** boot).
2. Hands off. Count the `BOOT` lines.

**You should see** boot → three seconds → panic → boot, repeating, the `crashes=` number rising,
until `crashes=3`: then `SAFE,…,sensor not started,press c to clear` once a second. No D lines.
3. Press **`c`**. `BOOT,reason=SW,crashes=0,…` and the D lines come back.

### B3 · The fault the watchdog cannot see

**Do this**
1. Press **`g`** (GUARDED). Pull **SDA** for 10 s. Push it back.

**You should see** STALE, then FAULT, then OK — and **no reset**. The sensor task kept running and
kept feeding the watchdog the whole time; only the output task's freshness check caught the fault.

### B4 · The report
Close the monitor. `python scripts/fault_report.py <this log>`. The BOOT lines and the SAFE count
are at the top.

**→ Record sheet, Part B**

---

## Sprint · Your own device (10:30–11:00, 11:10–11:55)

1. Copy **`FAULT_TABLE.md`** into your team repo. Three rows, **your** device, **your** sensor.
2. For each row, **cause the fault on the bench first** and write what the device actually did,
   before you change anything. "Probably shows an error" is not an observation.
3. Pick the row whose current behaviour is worst (silent wrong output beats a crash for worst).
   Add one detection to your firmware. Cause the fault again. Log it.
4. If your device prints a line per output, make it say which state it is in. If it uses the
   same D line format as `fault_guard.cpp`, `fault_report.py` will read your log directly.
5. Commit `FAULT_TABLE.md` and the before / after logs **before you leave**.
