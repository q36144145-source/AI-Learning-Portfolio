"""test_fault_report.py - checks fault_report.py against logs whose answer is known.

The logs are made by a small model of fault_guard.cpp's output task (same thresholds, same
line format), so each case knows how many lines should be shown as OK while bad.
Run from the pack folder:   python scripts/test_fault_report.py
Prints one line per case and 'N of N cases as expected'. Exit 0 only if all pass.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "fault_report.py")
SKETCH = os.path.join(HERE, "..", "sketches", "fault_guard.cpp")


def sim(mode, seconds, bad_windows=(), stuck_windows=(), start_ms=2100):
    """bad_windows: (from_s, to_s) with no fresh sample; stuck_windows: identical samples."""
    lines, seq, last_ms, stuck, err = [], 0, 0, 0, 0
    st, bad_since, good_since = "OK", 0, 0
    t, n = start_ms, 0
    next_print = start_ms
    while t < start_ms + seconds * 1000:
        s = (t - start_ms) / 1000.0
        if any(a <= s < b for a, b in bad_windows):
            err += 1
        else:
            seq += 1; last_ms = t
            stuck = stuck + 1 if any(a <= s < b for a, b in stuck_windows) else 0
        if t >= next_print:
            next_print += 100
            age = t - last_ms if seq else t
            bad = age > 200 or stuck >= 25
            if bad:
                bad_since = bad_since or t; good_since = 0
            else:
                bad_since = 0; good_since = good_since or t
            if st == "FAULT":
                if not bad and t - good_since >= 1000:
                    st = "OK"
            elif bad:
                st = "FAULT" if t - bad_since >= 800 else "STALE"
            else:
                st = "OK"
            g = mode == "GUARDED"
            show = (not g) or st == "OK"
            v = ("0.012", "-0.034", "1.001") if show else ("", "", "")
            why = ("age" if age > 200 else ("stuck" if stuck >= 25 else "")) if g else ""
            n += 1
            lines.append("D,%d,%d,%d,%d,%s,%s,%s,%d,%d,%s,%s,%s" %
                         (n, t, seq, age, v[0], v[1], v[2], err, stuck, mode, st if g else "OK", why))
        t += 20
    return lines


def run(text, *args, encoding="utf-8"):
    fd, p = tempfile.mkstemp(suffix=".log"); os.close(fd)
    with open(p, "w", encoding=encoding, newline="\n") as f:
        f.write(text)
    r = subprocess.run([sys.executable, "-I", TOOL, p] + list(args), capture_output=True,
                       text=True, encoding="utf-8")
    os.remove(p)
    return r.returncode, r.stdout


def summary(out, mode):
    m = re.search(r"^\s+%s\s+(\d+) of (\d+) bad lines" % mode, out, re.M)
    return (int(m.group(1)), int(m.group(2))) if m else None


cases = []


def case(name):
    def deco(f):
        cases.append((name, f)); return f
    return deco


HDR = "# fault_guard\nBOOT,reason=POWERON,crashes=0,limit=3,wdt_s=3\nIMU,addr=0x68,who=0x68\n"


@case("naive, sensor unplugged 10 s: every bad line shown as OK")
def _():
    code, out = run(HDR + "\n".join(sim("NAIVE", 20, bad_windows=[(5, 15)])) + "\n")
    ok, bad = summary(out, "NAIVE")
    return code == 0 and bad > 90 and ok == bad and "first STALE/FAULT: never" in out


@case("guarded, sensor unplugged 10 s: none shown as OK, STALE then FAULT")
def _():
    code, out = run(HDR + "\n".join(sim("GUARDED", 20, bad_windows=[(5, 15)])) + "\n")
    ok, bad = summary(out, "GUARDED")
    st = int(re.search(r"first STALE/FAULT: \+(\d+) ms", out).group(1))
    ft = int(re.search(r"first FAULT:\s+\+(\d+) ms", out).group(1))
    back = int(re.search(r"OK again:\s+\+(\d+) ms", out).group(1))
    return code == 0 and ok == 0 and 200 < st <= 320 and 1000 <= ft <= 1120 and back >= 1000


@case("guarded, frozen values: caught as stuck")
def _():
    code, out = run(HDR + "\n".join(sim("GUARDED", 15, stuck_windows=[(5, 10)])) + "\n")
    return code == 0 and "stuck values" in out and summary(out, "GUARDED")[0] == 0


@case("naive, frozen values: shown as OK, found from the stuck column")
def _():
    code, out = run(HDR + "\n".join(sim("NAIVE", 15, stuck_windows=[(5, 10)])) + "\n")
    ok, bad = summary(out, "NAIVE")
    return code == 0 and "stuck values" in out and ok == bad > 0


@case("no bad data: zero episodes")
def _():
    code, out = run(HDR + "\n".join(sim("GUARDED", 10)) + "\n")
    return code == 0 and "no bad data in this stretch" in out and summary(out, "GUARDED") == (0, 0)


@case("both modes in one log: two stretches, two summaries")
def _():
    a = sim("NAIVE", 10, bad_windows=[(3, 6)])
    b = sim("GUARDED", 10, bad_windows=[(3, 6)], start_ms=13000)
    code, out = run(HDR + "\n".join(a) + "\nEVT,12950,mode GUARDED\n" + "\n".join(b) + "\n")
    return code == 0 and out.count("-- NAIVE") == 1 and out.count("-- GUARDED") == 1 \
        and summary(out, "GUARDED")[0] == 0 and summary(out, "NAIVE")[0] > 0


@case("a watchdog reset in the middle: split at BOOT, reasons listed")
def _():
    a = sim("NAIVE", 5)
    b = sim("NAIVE", 5)          # ms restarts after the reset
    text = HDR + "\n".join(a) + "\nE (7123) task_wdt: Task watchdog got triggered.\n" \
        "BOOT,reason=TASK_WDT,crashes=1,limit=3,wdt_s=3\n" + "\n".join(b) + "\n"
    code, out = run(text)
    return code == 0 and out.count("-- NAIVE") == 2 and "reason=TASK_WDT" in out


@case("reboot loop ending in SAFE: SAFE lines counted")
def _():
    text = HDR + "\n".join(sim("NAIVE", 3)) + "\n" + \
        "BOOT,reason=TASK_WDT,crashes=3,limit=3,wdt_s=3\n" + \
        "SAFE,crashes=3,last=TASK_WDT,sensor not started,press c to clear\n" * 4
    code, out = run(text)
    return code == 0 and "SAFE lines: 4" in out


@case("refuses: file does not exist")
def _():
    r = subprocess.run([sys.executable, "-I", TOOL, os.path.join(HERE, "no_such.log")],
                       capture_output=True, text=True)
    return r.returncode == 2 and "REFUSED" in r.stdout


@case("refuses: no D lines (wrong log)")
def _():
    return run("pair,1,2510,2490\npair,2,2400,2380\n")[0] == 2


@case("refuses: fewer than 20 D lines")
def _():
    return run(HDR + "\n".join(sim("NAIVE", 1)) + "\n")[0] == 2


@case("refuses: a cut line (wrong field count)")
def _():
    ls = sim("NAIVE", 5); ls[7] = ls[7].rsplit(",", 2)[0]
    code, out = run("\n".join(ls) + "\n")
    return code == 2 and "fields" in out


@case("refuses: unknown state word")
def _():
    ls = sim("GUARDED", 5); ls[3] = ls[3].replace(",OK,", ",FINE,")
    return run("\n".join(ls) + "\n")[0] == 2


@case("refuses: labelled OK but no value printed")
def _():
    ls = sim("GUARDED", 5); p = ls[4].split(","); p[5] = p[6] = p[7] = ""
    return run("\n".join([",".join(p) if i == 4 else l for i, l in enumerate(ls)]) + "\n")[0] == 2


@case("refuses: UTF-16 log (PowerShell 5.1 Tee-Object), and says how to fix it")
def _():
    code, out = run(HDR + "\n".join(sim("NAIVE", 5)) + "\n", encoding="utf-16")
    return code == 2 and "UTF-16" in out


@case("refuses: nonsense thresholds")
def _():
    return run(HDR + "\n".join(sim("NAIVE", 5)) + "\n", "--stuck-n", "1")[0] == 2


@case("the firmware's D format has the 12 fields this tool reads")
def _():
    src = open(SKETCH, encoding="utf-8").read()
    fmt = re.search(r'Serial\.printf\("D,([^"]*)\\n"', src).group(1)
    return len(fmt.split(",")) == 12


if __name__ == "__main__":
    good = 0
    for name, f in cases:
        try:
            ok = bool(f())
        except Exception as e:      # a crash is a failed case, not a crashed test run
            ok = False; name += "  (%s: %s)" % (type(e).__name__, e)
        good += ok
        print("%s  %s" % ("ok  " if ok else "FAIL", name))
    print("%d of %d cases as expected" % (good, len(cases)))
    sys.exit(0 if good == len(cases) else 1)
