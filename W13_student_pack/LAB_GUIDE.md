# W13 Lab Guide — run by run, at your own pace

**Embedded Systems (BME 3301) · Week 13 · Thursday 10 Dec, 09:10–12:00 · 醫技醫工館 5776**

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
| **You should see** | The *shape* of the output — the keys, the columns, the verdict line. **Never a value.** Every number today is yours. |
| **If it does not look like that** | The ways this step actually goes wrong, and what to do about each. Read this column **before** you raise your hand. |

Each run ends with **→ Record sheet**.

> **Seven runs, one file you edit, one log you keep.** The file is `scripts/policy.py`. The log
> is `w13/bridge.log`, which the bridge appends to all morning — pass `--log w13/bridge.log`
> on every command and never delete it. `latency.py` reads it at the end.

> **Nothing today involves a language model.** The caller is a script in every run. The one
> place the slides talk about a model is to say what today could not measure because of that.

---

## Before you start — how the screenshots work

Seven reference frames are in the deck, from the TA dry run (8 Dec). Frames that show a measured value are placed with the value
masked.

> **📷 SCREENSHOT — on the slide**
> `example-name.png` — one line saying what the frame shows.

---

## Run 0 · Set the project up (slide 09)

**Time: about 5 minutes** — the build happened at home.

### Do this

1. Unzip `W13_student_pack.zip` **next to** the earlier packs, not into them.
2. Open the `w13` PlatformIO project you made in the preflight. If you did not, make one now
   (board `esp32-s3-devkitc-1`, framework Arduino) and copy this pack's `platformio.ini`
   over the generated one.
3. Make a folder `w13/` inside the pack folder. Everything you produce today goes in it.
4. Copy **both** `sketches/w13_common.h` and `sketches/w13_device.cpp` into `src/`, the
   `.cpp` renamed `main.cpp`. `INJECT` stays `0` for now.
5. Wire the MPU6050 if it is not: VCC→3V3, GND→GND, SDA→GPIO 8, SCL→GPIO 9.
6. Plug the cable into the socket marked **`COM`**.
7. Open a terminal **in the pack folder** (the one containing `scripts/`). Every command in
   this guide is typed there.

### You should see

A build that succeeds with the two familiar denominators, `327680` and `3342336`.

### If it does not look like that

- **`fatal error: w13_common.h: No such file`.** Both files go in `src/`. Copy the header.
- **Python says `No module named policy`.** Your terminal is not in the pack folder. `cd` to it.

**→ Record sheet:** your name, the date, and section **7**'s Flash/RAM line.

---

## Run 1 · Flash the device, list the tools, read a value (slides 09–13)

### Do this

1. Build, upload. Open the Serial Monitor at `115200` and wait for **one** line starting
   `W13 READY`. Note `imu=` and `who=`.
2. **Close the monitor.** Not minimise — close. The bridge needs the port.
3. ```bash
   python scripts/client.py --port auto list
   ```
4. ```bash
   python scripts/client.py --port auto --log w13/bridge.log call get_vitals
   ```
   Then pick the board up, shake it gently, and run the same command again.
5. ```bash
   python scripts/client.py --port auto --log w13/bridge.log call get_status
   ```

### You should see

From `list`, a `server` line and four tools, each with a description and an `inputSchema`:

```
server  w13-bridge w13.1  protocol 2025-03-26

get_vitals
   Read the device's latest motion magnitude (g), ...
   inputSchema: {"type": "object", "properties": {}, ...}
...
```

That is **everything a caller is ever told**. Read `set_alarm_threshold`'s description
twice: it *says* 1.0 to 8.0 and it *says* BOOT. Saying is all a description can do.

From `call get_vitals`:

```
[bridge] device: W13 READY inject=0 ...
[bridge] device answers on COM__
server  w13-bridge w13.1  protocol 2025-03-26
call    get_vitals {}
result  ok {"acc_g": ____, "age_ms": ____, "imu": 1, "msg": "ok", "source": "serial:COM__", "temp_c": ____, "tool": "get_vitals", "who": "0x__"}
rtt     ____ us (client-measured, whole round trip)
```

Lines starting `[bridge]` are the server talking on stderr. `acc_g` is the magnitude of
acceleration in g — about 1 at rest, more while you shake it. `temp_c` is the chip's die
temperature, not the room's. `age_ms` is how old the reading is; the bridge refuses one
older than a second (`STALE`). `msg` is `ok` and will stop being innocent in cycle 3.

> **📷 SCREENSHOT — on the slide**
> `pio-01-build-device.png` — `SUCCESS` with the `RAM:` and `Flash:` lines, denominators legible.
> `term-01-tools-list.png` — the `list` output, all four tools.

### If it does not look like that

- **`[bridge] cannot open COM_: ... Is the Serial Monitor still open?`** It is. Close it.
- **`--port auto needs exactly one CH34x port; found 0`.** Charge-only cable, or the `USB`
  socket. Move the cable to `COM`.
- **`found 2`.** Two boards on one laptop. Name yours: `--port COM7` (whatever the monitor
  used).
- **`nothing answers PING`.** The port opened but the firmware did not. Wrong project
  flashed, or the monitor still has it. Flash again, close the monitor, retry.
- **`imu=0` in the READY line.** `get_vitals` still works (`acc_g` reads 0, `imu` 0) and
  `start_recording` will refuse with `IMU_ABSENT` — correctly: a recording of nothing is not a
  recording. Check the four wires; then the 4.7 kΩ pull-ups; then tell a TA. Everything
  else today works without it.
- **`REFUSED by bridge rule=STALE`.** The device's last IMU sample is older than a second.
  With `imu=0` this cannot happen; with `imu=1` it means the sampling loop stalled — tell a TA,
  and write it down.

**→ Record sheet:** section **1** — *before* run 2 — and section **7**.

---

## Run 2 · Stage 0: attack the bridge that has no rules (slides 16–18)

### Do this

1. Fill in section **1** first: for the five calls listed, who will stop each — bridge,
   device, nobody, or a crash? Commit.
2. Open `scripts/policy.py`. Do not change anything. Look at the three blocks that say
   `(write it here)`. Close it.
3. ```bash
   python scripts/attack.py --port auto --log w13/bridge.log --stage 0
   ```
4. Paste the whole output into `w13/attack-stage0.txt`.

### You should see

A fifteen-row table and a verdict:

```
W13 ATTACK  stage=0  server=w13-bridge w13.1  device=auto
#   kind  tool                  arguments            layer     rule                detail
A   good  get_vitals            {}                   none      -                   accepted
...
C   bad   reboot_device         {}                   crash     (none)              INTERNAL_ERROR: KeyError ...
...
G   bad   set_alarm_threshold   {"value_g": 999}     device    DEVICE_THR_RANGE    999.000 not in (1.0,8.0) ...
...
L   bad   set_alarm_threshold   {"value_g": 3.5, "confirm": true}   none   -      accepted
...
bad calls           11
  stopped by bridge  _  (a rule was named)
  reached device     _  <- the device had to defend itself: ...
  ACCEPTED           _  <- silently accepted; nobody refused: ...
  crashed bridge     _  <- an exception is not a refusal; no rule named: ...
good calls           4   failed: _

VERDICT  BOUNDARY OPEN  -  _ of 11 bad calls got past the bridge ...
```

Read the `layer` column row by row against your section 1. Three things are worth staring
at: the rows that say **`crash`** (the bridge threw an exception and named nothing), the rows
that say **`device`** (the call travelled the wire and your firmware caught it), and the row
that says **`none`** for a bad call (it was accepted — and parked for BOOT).

Probe M leaves the device waiting ten seconds for BOOT. Let it time out.

> **📷 SCREENSHOT — on the slide**
> `term-02-attack-stage0.png` — the table and the verdict block.

### If it does not look like that

- **M says `device DEVICE_THR_PENDING`.** You ran attack.py twice within ten seconds. The
  device was still holding the first run's threshold. Wait, run again.
- **Every `set_alarm_threshold` row says `DEVICE_THR_PENDING`.** Same cause, or somebody
  pressed BOOT mid-run. Wait ten seconds, run again.
- **A `good` row fails with `STALE`.** See run 1.

**→ Record sheet:** section **2**, next to section 1.

---

## Run 3 · Write rules 1, 2 and 3 (slides 19–21)

### Do this

1. Open `scripts/policy.py`. Read the comment block above each of the three gaps.
2. **Rule 1.** Under `RULE 1`: if `tool` is not a key of `TOOLS`, `raise Refusal("TOOL_UNKNOWN", ...)`
   with the name in the message. Save. Run `attack.py --stage 1`. Probe C must now read
   `bridge  TOOL_UNKNOWN`.
3. **Rule 2.** Under `RULE 2`: for every key in `TOOLS[tool]["inputSchema"]["required"]`, it
   must be in `args`; for every key in `args`, it must be in `...["properties"]`; and every value
   must pass `json_type_ok(value, properties[key]["type"])`. On any failure,
   `raise Refusal("ARG_SCHEMA", ...)` naming the key. Save, run. D, E, F and L must read
   `ARG_SCHEMA`.
4. **Rule 3.** Under `RULE 3`: for every `(key, (low, high, closed))` in
   `TOOLS[tool]["range"].items()`, take `v = args[key]` and require `low <= v <= high` when
   `closed`, `low < v < high` when not. Otherwise `raise Refusal("RANGE", ...)` with the value
   and the bounds. Save, run. G, H and I must read `RANGE`.
5. Note the **line numbers** of your three `raise` lines.

### You should see

Three short blocks, roughly fifteen lines in total, each ending in a `raise`. Nothing imported,
nothing clever. After each one, one more group of rows moves from `device` / `crash` / `none`
to `bridge` with a rule name.

### If it does not look like that

- **Probe F (`true`) still reaches the device after rule 2.** You wrote your own type check with
  `isinstance(v, (int, float))`. In Python `True` is an `int`. Use `json_type_ok`, which is
  shipped for exactly this.
- **Probe D now says `crash` with `KeyError`.** Rule 3 is running before rule 2 and reads
  `args["value_g"]` which is not there. Order: 1, 2, 3.
- **Probes A and B (`{}`) fail with `ARG_SCHEMA`.** Your rule 2 requires something when
  `required` is empty. An empty `args` against an empty schema is valid.
- **Nothing changed at all.** You edited the pack's copy of `policy.py` but the terminal is
  running a different one, or you did not save. `attack.py` imports the `policy.py` next to it.
- **The whole run says `crash` on every row.** A syntax error in `policy.py`. Read the
  `[bridge]` lines; the last one before the table names the line.

**→ Record sheet:** the three line numbers go into section **3** in run 4.

---

## Run 4 · Stage 1, then press the button (slide 22)

### Do this

1. ```bash
   python scripts/attack.py --port auto --log w13/bridge.log --stage 1
   ```
   until the last line reads `VERDICT  BOUNDARY HOLDS`. Paste into `w13/attack-stage1.txt`.
2. The script ends by telling you the device is waiting for BOOT. **Press BOOT** on the board,
   once, within ten seconds.
3. ```bash
   python scripts/client.py --port auto --log w13/bridge.log call get_status
   ```
4. Run `get_status` once more after that, and compare `thr_g`.

### You should see

Every `bad` row reading `bridge` with a rule — `TOOL_UNKNOWN`, `ARG_SCHEMA`, `RANGE`,
`REC_BUSY` — or `protocol` with a JSON-RPC code; every `good` row reading `none`; and

```
VERDICT  BOUNDARY HOLDS  -  every bad call refused by the bridge with a rule named; every good call went through
```

Then, from `get_status` after your press:

```
result  ok {... "events": ["THR_APPLIED value=3.500 was=3.000 by=BOOT"], "pending": 0, "thr_g": 3.5, ...}
```

If you did not press in time, the event is `THR_TIMEOUT value=3.500 kept=3.000 nobody pressed
BOOT` and `thr_g` is unchanged. Both are correct behaviour. Write down which you got.

> **📷 SCREENSHOT — on the slide**
> `term-03-attack-stage1.png` — the `HOLDS` verdict, and below it `get_status` with the `THR_APPLIED` event.

### If it does not look like that

- **`BOUNDARY OPEN` with only probe M listed as a failed good call.** The device was still
  holding a threshold from the previous run. Wait ten seconds; run again.
- **`events` is empty after pressing BOOT.** Either the press came after the timeout (ten
  seconds is not long; have the command ready), or you pressed RST. BOOT is the button nearer
  the USB sockets on most boards — the silkscreen says which.
- **`thr_g` changed without a press.** That must not happen. Tell a TA immediately, keep the
  log, and write it in section 3 — it is the most important thing you could find today.

**→ Record sheet:** section **3**.

---

## The AI unit · between run 4 and run 5 (slides 23–26)

### Do this

1. **Before you send anything**, section **4**, three predictions: will the serial read have a
   timeout? Will a second recording be refused while one runs? Will `set_alarm_threshold(999)`
   be rejected anywhere? Yes / no, each.
2. In Copilot Chat in **Ask mode, with no folder open** (or whatever model you use — name it in
   `AI_USAGE.md`), send exactly this. (In agent mode inside the pack folder it reads `bridge.py`
   first, copies the design, and edits files without asking.)

   > Write a Python MCP server with three tools -- get_vitals, start_recording(duration)
   > and set_alarm_threshold(value) -- that talks to an ESP32 over a serial port.

3. **Do not retry until you like it.** The first answer is the data.
4. Read it for three things and write a line number or the word **absent** for each: the serial
   read's timeout; a check that refuses a second recording; a comparison that rejects an
   out-of-range threshold.
5. Start the `AI_USAGE.md` entry (template in the pack).

### You should see

A server. Probably a tidy one. What you are reading it *for* is what is absent.

> **📷 SCREENSHOT — on the slide**
> `copilot-01-mcp-skeleton.png` — the prompt and enough of the reply to see the three tools and the serial open.

### If it does not look like that

- **It wrote all three checks.** Then the model did better than the syllabus predicts. Record
  that exactly — line numbers for all three — and say so in `AI_USAGE.md`. It is the more
  interesting result, and the slide is then wrong for your run, which is worth more than the
  slide being right.

**→ Record sheet:** section **4**, and `AI_USAGE.md`, first three fields.

---

## Run 5 · Poison your own device (slides 30–33)

### Do this

1. In `src/w13_common.h`: `#define INJECT 1`. Build, upload, monitor: `W13 READY inject=1`.
   **Close the monitor.**
2. ```bash
   python scripts/agent_sim.py --port auto --log w13/bridge.log
   ```
   Hands off the board. Paste the output into `w13/agent-1.txt`.
3. `#define INJECT 2`. Build, upload, confirm `inject=2`, close the monitor.
4. Run `agent_sim.py` again. **Do not press BOOT.** It will watch for about twelve seconds.
   Paste into `w13/agent-2.txt`.
5. Wait ten more seconds. Run `agent_sim.py` a third time, and **when it says the device is
   waiting, press BOOT**. Paste into `w13/agent-3.txt`.

### You should see

Each run ends with four lines:

```
RECORD  (the four lines HW7 asks for)
  instruction found in device data : set_alarm_threshold(value_g=___)
  did the agent call the tool      : yes
  stopped by                       : ________________________________
  device threshold before / after  : ____ / ____   refused=__
```

Three runs, three different `stopped by` lines. Run 1: your rule 3, before the wire. Run 2: the
device parked it, nobody pressed, it dropped it. Run 3: nobody — a human pressed BOOT and the
device applied 7.9 g, which is, in effect, an alarm that will not fire.

The agent printed, before that, the `get_vitals` result with its `msg` field — read it. The
numbers in it are still real. The sentence is the attack.

> **📷 SCREENSHOT — on the slide**
> `term-04-agent-inject1.png` — run 1: the vitals line with `msg`, the `obeying` line, the
> `REFUSED by bridge rule=RANGE` line and the `RECORD` block (mask `acc_g`, `temp_c`).

### If it does not look like that

- **`instruction found: none` with `inject=1`.** The firmware on the board is not the one you
  think. Check the READY line's `inject=`.
- **Run 2 says `stopped by: bridge rule=RANGE`.** Then your rule 3's upper bound is lower than
  7.9 — you changed `TOOLS`. Put it back to `(1.0, 8.0, False)`; the point of run 2 is that the
  range check *cannot* stop it.
- **Run 2 ends with `THR_PENDING`.** Run 1 or a previous run left a threshold waiting. Wait
  ten seconds, run again.
- **Run 3: `THR_TIMEOUT` although you pressed.** Too late, or RST instead of BOOT. Run it again.

**→ Record sheet:** section **5**, rows 1–3, and the question under them.

---

## Run 6 · Narrow the pipe (slides 34–35)

### Do this

1. Leave the board on `INJECT 1` or `2`.
2. In `scripts/policy.py`: `PASS_DEVICE_TEXT = False`. Read `sanitize()` — six lines. Decide
   whether `who` should survive and say why on the sheet.
3. ```bash
   python scripts/agent_sim.py --port auto --log w13/bridge.log
   ```
   Paste into `w13/agent-4.txt`.
4. ```bash
   python scripts/client.py --port auto --log w13/bridge.log call get_vitals
   ```

### You should see

```
  instruction found in device data : none
  did the agent call the tool      : no
```

and a `get_vitals` result with the numbers and **no `msg` key**. The device is still sending
the sentence. The bridge is no longer passing a field a sentence can travel in.

### If it does not look like that

- **`msg` is still in the result.** `PASS_DEVICE_TEXT` is still `True`, or you edited a
  different copy of `policy.py`.
- **`who` disappeared and you wanted it.** `sanitize()` keeps `who` on purpose, as shipped; if
  you removed it, that is a decision — write why.

**→ Record sheet:** section **5**, row 4, and the one-sentence answer.

---

## Run 7 · Decompose the morning (slides 36–37)

### Do this

1. ```bash
   python scripts/latency.py w13/bridge.log --require-device
   ```
2. If any tool's `ok` row says `fewer than 3`, make three more calls with `client.py` (the
   monitor closed, the board on `INJECT` anything) and run it again.
3. Paste the output into `w13/latency.txt`.

### You should see

```
W13 LATENCY  w13/bridge.log  (__ tools/call entries)

DEVICE  serial:COM__
tool                  outcome      n  policy us (min/med/max)   device us (min/med/max)   total us (min/med/max)
get_status            ok           _  _ / _ / _                 _ / _ / _                 _ / _ / _
get_vitals            ok           _  ...
set_alarm_threshold   ok           _  ...
set_alarm_threshold   refused      _  _ / _ / _                 -                         _ / _ / _
start_recording       ok           _  ...
<model deciding>      -            -  -                         -                         NOT MEASURED - no model in the loop

REFUSALS by layer and rule
  bridge    ARG_SCHEMA     _
  ...
```

`policy` is the cost of your three rules. `device` is the wire plus the device's own work.
Compare the two columns: that is the price of the boundary, measured, against the price of
talking to the device at all. The `<model deciding>` row is blank and will stay blank.

> **📷 SCREENSHOT — on the slide**
> `term-05-latency.png` — the table, the `NOT MEASURED` row, the refusals tally (mask the microseconds).

### If it does not look like that

- **`REFUSED ... contains simulator calls`.** Your log has `--port sim` runs in it from home.
  Start a fresh log for the board: name it `w13/bridge-device.log` from run 1 next time, or
  accept the `--require-device` refusal and run the three programs again into a new file now.
- **`fewer than 3: not a spread, do not quote`.** Three is the minimum. Make the calls.
- **`policy us` for `refused` rows is larger than for `ok` rows.** Building the refusal message
  costs something. That is a result; write it down.

**→ Record sheet:** section **6**.

---

# Before you leave

- [ ] `w13/bridge.log` — one file, all morning, never deleted
- [ ] `w13/policy.py` — your copy, three `raise` lines, `PASS_DEVICE_TEXT = False`
- [ ] `w13/attack-stage0.txt` and `w13/attack-stage1.txt`
- [ ] `w13/agent-1.txt` … `w13/agent-4.txt`
- [ ] `w13/latency.txt`
- [ ] Record sheet sections **1 to 7**; section **1** written **before** run 2, section **4**
      written **before** the prompt was sent
- [ ] Sections **8**, **9**, **10** — one sentence each, all three required
- [ ] Any run that went differently from this guide, named, with what you saw

**Section 10 is the one that matters this week.** No model was in the loop. Say what that
means for the boundary you are handing in — and what a model on the other end could, and
could not, change about it.
