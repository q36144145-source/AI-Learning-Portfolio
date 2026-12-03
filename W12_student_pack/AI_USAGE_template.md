# AI_USAGE.md — the two W12 entries

Append these to the `AI_USAGE.md` already in your repo. Same four fields as every
week: **what I asked · what it answered · how I checked · what I changed.**

The third field is the one that is marked. This week an entry whose "how I checked"
says *"the design looked complete"* scores nothing — a complete-looking design is
precisely what the model is good at, and precisely what today is about.

---

## Entry 1 — the seven-day recorder (cycle 1, slides 17–19)

```markdown
### 2026-11-26 · "design a wearable ECG recorder that runs 7 days"

**Tool** GitHub Copilot Chat / <model name and version>

**What I asked**
> Design a wearable ECG recorder that must run for 7 days continuously. Include the
> hardware selection, the sampling strategy and the communication method.

**What it answered**
<Paste the component list, the sampling rate, and the communication choice. You do
not need the whole reply. You DO need to answer, in one line each:
 - Did it give ANY current, in mA or uA, for ANY component?           yes / no
 - Did it give a battery capacity, in mAh?                              yes / no
 - Did it say whether 7 days is ACHIEVABLE with what it proposed?       yes / no
 - If it gave numbers: did it say where they came from?                 yes / no >

**How I checked**
<Not "it looked complete". Which rows of your currents.txt did you fill from ITS
components, with what sources, and what did budget.py say the design would last -
with your run 3 duty cycle, and with a capacity you chose and wrote down. e.g.
"It named an ESP32-S3, a 250 Hz ECG front end and BLE every second, and asserted
7 days. I put the datasheet modem-sleep and deep-sleep rows into currents.txt,
used my measured duty of X %, 500 mAh at 0.85, and budget.py gave Y days." >

**What I changed**
<What would have to change - duty cycle, sleep mode, radio interval, capacity -
for the number to reach 7 days, and whether that is still the device it described.>
```

### The four checks, so you have something concrete to answer with

1. **Is there a current anywhere in the answer** — or only part names and features?
2. **Is there a capacity** — or does "7 days" float free of any mAh?
3. **Does it say whether the target is met** — or only how to build the thing?
4. **If there are numbers, do they carry a source and a condition** — or are they
   "typical"?

If the answer to all four is no, that is not the model writing a bad design. The
design may be perfectly good. **You asked how, and it told you how.** That is the whole
of Principle 09.

---

## Entry 2 — the datasheet row (cycle 3, slide 42)

```markdown
### 2026-11-26 · asking the model for the ESP32-S3 sleep current

**Tool** <as above>

**What I asked**
> <your prompt, verbatim - e.g. "What is the deep-sleep current of the ESP32-S3?">

**What it answered**
<the figure(s) it gave, and whether it named a condition, a table, or a version>

**How I checked**
<Open the ESP32-S3 Series Datasheet, section "Current Consumption", table "Current
Consumption in Low-Power Modes". Which row did the model's number match, if any?
Did it name the condition (what stays powered)? Was the datasheet version the one
it was describing? Write the row you actually put in currents.txt and why.>

**What I changed**
<which number went into currents.txt, with its source line, and whether it was the
model's>
```

---

## Why the third field is the whole assignment

Slide 45 is the wall this week runs into:

> The row you could not measure is the row that decides the answer.

Which means "the model gave a number and it seemed reasonable" is not a check — it is
the exact failure the session is built to show. A check is something that produces a
number you did not have before, with its source attached. This week that is a
`budget.py` output built on your own duty cycle and a currents file with a citation on
every line.

If you genuinely could not check something, write **"not verified"** and say why. That
is an honest entry and it is marked as one. An unchecked claim presented as a checked
one is not.
