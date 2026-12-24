# Fault Table — [team name], [device name]

Copy this file into your team repo. One row per fault; **at least three**. Every "observed"
cell is something you saw on the bench today, with the log file named. Nothing guessed.

| # | Fault | How we cause it on the bench | Observed BEFORE (log) | Detection we added: check + threshold | What the user sees now | Observed AFTER (log) |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

Good fault rows to start from (pick the ones your device can really have):

- the sensor disconnects (a jumper, a loose electrode, a dead module)
- the sensor answers but its value is stuck, saturated or out of range
- a task stops (a busy loop, a blocked queue, a mutex never given back)
- the radio link drops in the middle of a session
- power dips or the battery runs low
- the device resets in the middle of a measurement

**Which row was worst before today, and why** (silent wrong output is worse than a crash):

&nbsp;

**The one detection we implemented today** (file, function, threshold, and why that threshold):

&nbsp;

**What we did NOT fix, and the reason:**

&nbsp;
