# W13 Student Pack — The Bridge and the Boundary

**Embedded Systems (BME 3301) · Week 13 · Thursday 10 Dec, 09:10–12:00 · 醫技醫工館 5776**

Everything you run in class today is in this folder. You do not have to type any of it
from the slides — the files here are character-for-character identical to what is
projected.

**`PREFLIGHT.md` is required before you come to class.** About fifteen minutes, needs
internet once (one `pip install`), needs the board. Do it on the weekend, **before** HW6 is
due on Wednesday night — not after.

---

## What today is, and what it is not

Today you run a real **MCP server** on your own laptop. It exposes four things your board
can do as four *tools*, over the serial port, to whatever connects to it. Then you put
three different callers on the other end — a plain client, a script that sends fifteen
calls of which eleven are bad, and a deliberately gullible "agent" that obeys any
instruction it reads — and you watch **which layer refuses what**.

The subject is the **boundary**, not the demo. An agent that can call
`set_alarm_threshold()` is a different object from one that can call `get_vitals()`. You
write the rules that make the difference (three of them, in one file), you attack your own
rules, and you make your own device carry an instruction aimed at whoever reads it. The
refusal records are the deliverable.

Here is the honest part. **No language model is in the loop today.** The syllabus wrote
this week around a chat bot and a cloud API key; neither is available, and neither is
required. The caller is a script. A script obeys every instruction it reads; a model obeys
some, sometimes, and nobody in the room can measure which — so the boundary is built and
tested against the script, and the model's behaviour is left as the open column it is.
Putting a model on the other end is a separable extension (`EXTENSION_LLM.md`). Nothing in
the grade depends on it.

Also: the kit has no heart-rate or SpO₂ sensor, so the device reports what it can
measure — motion magnitude from the MPU6050 and the chip's die temperature. A field that
does not exist is better than a field that is invented.

## What is in here

```
platformio.ini              W07's six lines, unchanged
sketches/
  w13_common.h              the knobs (INJECT, the limits, the pins). Included by the sketch
  w13_device.cpp            the device: a line protocol, its own range checks, a button
scripts/
  bridge.py                 the MCP server. Standard library + pyserial. You do not edit it
  policy.py                 THE BOUNDARY. The only file you edit today. Three rules are blank
  client.py                 a minimal MCP client: list tools, call one, send a raw message
  attack.py                 fifteen calls; a table of which layer answered each; a verdict
  agent_sim.py              the gullible agent: reads vitals, obeys what it finds in them
  latency.py                decomposes the bridge's own log into segments; refuses thin data
LAB_GUIDE.md                run by run, at your own pace. Work from this in class
RECORD_SHEET.md             fill this in as you go. It is the deliverable
AI_USAGE_template.md        the one entry you owe in AI_USAGE.md
EXTENSION_LLM.md            optional: the same bridge, a model on the other end
HW7.md                      the assignment, due Wed 16 Dec 23:59
PREFLIGHT.md                do this before class
```

`bridge.py`, `client.py`, `attack.py`, `agent_sim.py` and `latency.py` are **standard
library only**. The one install is `pyserial`, for the real port; `--port sim` runs
everything without it (and without a board).

## The runs

| Run | What | Edit first | Produces |
|---|---|---|---|
| 1 | flash `INJECT 0`; `client.py list`; `call get_vitals` ×2 | — | `w13/bridge.log` begins; sheet §1, §7 |
| 2 | `attack.py --stage 0` | nothing — `policy.py` as shipped | sheet §2 |
| 3 | write rules 1–3 in `policy.py` | `policy.py` | three `raise` lines |
| 4 | `attack.py --stage 1`; press BOOT; `get_status` | — | sheet §3 |
| — | AI unit: ask for an MCP server skeleton; three tests | — | sheet §4, `AI_USAGE.md` |
| 5 | `agent_sim.py` with `INJECT 1`, then `INJECT 2` twice | `w13_common.h` | sheet §5 rows 1–3 |
| 6 | `PASS_DEVICE_TEXT = False`; `agent_sim.py` again | `policy.py` | sheet §5 row 4 |
| 7 | `latency.py w13/bridge.log --require-device` | — | sheet §6 |

Run 1 is about five minutes. Runs 2 and 4 are a few seconds each plus a ten-second wait
while the device holds a threshold for BOOT. Run 5 is three reflashes and about a minute
of waiting. Run 7 is instant.

## What you produce today

| File | From |
|---|---|
| `w13/bridge.log` | every run (the bridge appends; keep one file all morning) |
| `w13/policy.py` | your copy, with three `raise` lines and `PASS_DEVICE_TEXT = False` |
| `w13/attack-stage0.txt`, `w13/attack-stage1.txt` | the two tables, pasted |
| `w13/agent-1.txt` … `w13/agent-4.txt` | the four `RECORD` blocks, pasted |
| `w13/latency.txt` | `latency.py` output, pasted |
| `RECORD_SHEET.md` | filled in |
| `w13/AI_USAGE.md` entry | one |

Plus the Google Form before you leave.

## How the three programs talk

```
client.py / attack.py / agent_sim.py        bridge.py + policy.py             w13_device.cpp
        (the caller)              stdio          (the MCP server)         serial       (the device)
   JSON-RPC, one line  ───────────────────►  policy.check()  ───────────────────►  parse, range,
   per message         ◄───────────────────  sanitize()      ◄───────────────────  state, BOOT
```

The caller starts `bridge.py` as a child process and talks to it on its stdin/stdout —
that is MCP's stdio transport, and it is why **nothing in `bridge.py` may `print()` to
stdout**; everything it wants to say goes to stderr, which you will see in your terminal
prefixed `[bridge]`.

The bridge is the **only** program that opens the serial port. **Close the PlatformIO
Serial Monitor before any run** — a port can be held by one program at a time, and the
error you get otherwise says so.

## The two gates

Every bad value has to get past two independent checks:

- **`policy.check()`** in the bridge, in Python, on your laptop — the three rules you
  write, plus one shipped (one recording at a time), plus two in `bridge.py` itself (a
  stale reading, a silent device).
- **The device's own parser**, in C, on the board — the same limits, written a second
  time, because a Python file on a laptop can be wrong, bypassed or replaced.

And one thing no text can do: **apply a threshold**. The device parks the request for
ten seconds and applies it only if a human presses **BOOT** on the board. Otherwise it
drops it and says so.

## Units and conventions

Every time in `latency.py` is **microseconds**, stamped by `time.perf_counter_ns()` inside
the bridge. Every refusal names its rule; a refusal without a rule name is a defect, and
`attack.py` counts it as one. Simulator output (`--port sim`) is labelled `sim` on every
line; `latency.py --require-device` refuses a log that contains any.

## If you have a logic analyser

Four pins carry markers: **GPIO4 alarm** (pulse), **GPIO5 recording** (high while a job
runs), **GPIO6 pending** (high while a threshold waits for BOOT), **GPIO7 refuse** (a 20 ms
pulse every time the device refuses a command). Not required for any number on the sheet;
the refusal pulse is the one worth seeing once.
