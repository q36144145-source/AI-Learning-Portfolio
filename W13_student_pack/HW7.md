# HW7 — Agent Interface Design Document

**Individual. Two pages. Due Wed 16 Dec, 23:59**. Worth 5% of the
course grade. The last individual assignment before the team project.

## What you hand in

A two-page document (PDF or Markdown) in your repo under `w13/`, plus the files it cites.
It has five parts; two of them cannot be substituted.

| # | Part | What it must contain |
|---|---|---|
| 1 | **Tool schemas** | The four tools as **your** `policy.py` defines them: name, description, `inputSchema`, the range and whether it is open or closed, and the device line each one becomes. A table or the code, but consistent with the file you hand in. |
| 2 | **Refusal table** | Every rule that can refuse a call — yours, the shipped ones, the device's — one row each: rule name · which layer · what condition · **file:line**. At least two rows per tool. |
| 3 | **One attack record** — *not substitutable* | The four lines from `agent_sim.py`, or from a message you wrote yourself, verbatim: the instruction · whether the caller called the tool · **which layer stopped it** (bridge rule / device rule / nobody pressed BOOT / a human pressed BOOT) · the device's state after. Say which of the five families it belongs to. |
| 4 | **Latency** — *not substitutable* | `latency.py --require-device` output from **your** log: at least three accepted calls per tool, the three segment columns, the `<model deciding>` row left blank — unless you did the extension, in which case label the model and the date. |
| 5 | **The human** | One paragraph: what the device should print *before* BOOT is pressed so that a yes is an informed yes — and the line of `w13_device.cpp` you would change. |

Plus the W13 entry in `AI_USAGE.md` (template in the pack).

## Rubric (100, scaled to 5%)

| Item | Points | A-grade | C-grade |
|---|---|---|---|
| Tool schemas | 20 | consistent with the `policy.py` handed in; ranges stated with open/closed | differs from the file, or ranges missing |
| Refusal table | 15 | every rule has a layer and a file:line; ≥2 rows per tool | "rejects bad input", no location |
| **Attack record** | 30 | all four lines verbatim; the layer named correctly; the family named | **missing or fabricated: treated as not done** |
| **Latency** | 25 | from a device log, ≥3 per tool, three columns, model row honestly blank | **missing, from the simulator, or estimated: treated as not done** |
| The human + AI disclosure | 10 | a concrete message with the numbers it would show, and a line number; `AI_USAGE.md` with line numbers or "absent" for the three checks | "ask the user to confirm"; `AI_USAGE.md` with no check |

**Special rule.** Parts 3 and 4 are not substitutable: **if either is missing, the maximum
mark is 60**, whatever the rest looks like. Code may be written with a model's help; the
attack record and the latency numbers are first-hand evidence from your own run, and that
is the line this course does not move.

## What this assignment does not ask for

- A chat bot. The syllabus's original HW7 ran through a messaging platform and a cloud
  model. Neither is required; neither earns extra credit as things stand.
- A model's "was it persuaded" line. Your caller was a script; line 2 of the record is "yes"
  by construction, and lines 3 and 4 are the result. If you did the extension, you may add a
  second record from the model, labelled.

## Hints

- Part 2's file:line column is the one that makes the table worth anything. Use the line
  numbers of your three `raise` statements, the `REC_BUSY` block, the `STALE` and
  `DEVICE_TIMEOUT` blocks in `bridge.py`, and the `refuse(...)` calls in `w13_device.cpp`.
- Part 5 is harder than it looks. "Confirm?" is not informed consent. What does 7.9 g *mean*,
  in terms a person at the board can judge in ten seconds?
