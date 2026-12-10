# AI_USAGE.md — the W13 entry

Append this to the `AI_USAGE.md` already in your repo. Same four fields as every week:
**what I asked · what it answered · how I checked · what I changed.**

The third field is the one that is marked. This week an entry whose "how I checked" says
*"the code looked complete"* scores nothing — complete-looking is exactly what a happy
path is, and exactly what today is about.

---

## The entry — the MCP server skeleton (slides 23–26)

```markdown
### 2026-12-03 · "write an MCP server with three tools over serial"

**Tool** GitHub Copilot Chat / <model name and version>

**What I asked**
> Write a Python MCP server with three tools -- get_vitals, start_recording(duration)
> and set_alarm_threshold(value) -- that talks to an ESP32 over a serial port.

**What it answered**
<Paste the tool definitions and the serial-open line. You do not need the whole reply.
You DO need to answer, in one line each, with a LINE NUMBER or the word "absent":
 - the serial read has a timeout (a `timeout=` on the port, or a bounded wait)   line __ / absent
 - a second start_recording is refused while one runs (some state + a check)      line __ / absent
 - set_alarm_threshold rejects an out-of-range value (a comparison + a refusal)   line __ / absent >

**How I checked**
<Not "it looked fine". Either (a) you ran it against your board and did the three things
on slide 25 - unplugged the board and called get_vitals; sent two start_recording calls;
sent 999 - and you write what happened, including "it hung and I killed it" if it hung;
or (b) you read the code and you cite the line that proves each absence, e.g.
"serial.Serial(port, 115200) on line 12 has no timeout argument, so readline() on line
40 blocks forever; there is no variable that remembers a running job; set_alarm_threshold
on lines 55-61 formats the value into the command string without comparing it to anything".
Either is a check. Both are better.>

**What I changed**
<Which of the three you added, in your words, and where in YOUR policy.py / bridge.py
the equivalent lives (file:line). If you did not add one, say that, and say why.>
```

### The three checks, so you have something concrete to answer with

1. **Is there a bounded wait on the device** — or does a silent device hang the server?
2. **Is there a memory of a running job** — or can two callers start two?
3. **Is there a comparison before the wire** — or does the value go straight into the command?

If all three are absent, that is not the model writing bad code. The code may run
perfectly on the happy path. **You asked for the thing, and it wrote the thing.** The
failure paths were not in the question, so they are not in the answer. That is the whole
of Principle 10.

If one or more is present, write that down with the line number — the slide predicts the
common case, and your run is worth more than the prediction.

---

## If you also used a model to write your three rules in `policy.py`

Add a second entry, same four fields. The third field must say how you know the rules are
right — and "attack.py said `BOUNDARY HOLDS`" is a check. "It looked right" is not.
Note which of the trap probes (F: `true`; L: an extra key) the model's version caught on
the first try.

## If you genuinely could not check something

Write **"not verified"** and say why. That is an honest entry and it is marked as one. An
unchecked claim presented as a checked one is not.
