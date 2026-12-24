"""fault_report.py - W16: what did the device show while its data was bad?

Reads a monitor log from sketches/fault_guard.cpp (or from your own firmware, if it prints
the same D lines) and reports, for each mode (NAIVE / GUARDED):

  * how many lines were labelled OK while the sample behind them was stale or stuck
    ("shown as OK while bad" - the number that matters)
  * each bad episode: when the data went bad, when the device first said STALE, when it said
    FAULT, and how long after the data came back it said OK again
  * every BOOT line (reset reason, crash counter) and every SAFE line

"Bad" is decided from the columns the firmware prints (age_ms, stuck), not from its own
state column - so the report can catch a device that says OK when it should not.

Usage:
    python scripts/fault_report.py <monitor.log> [--stale-ms 200] [--stuck-n 25] [--sample-ms 20]

Exit codes: 0 report written, 2 refused (the file cannot support a report). Refusals say why.
"""
import argparse
import re
import sys

FIELDS = ["n", "ms", "seq", "age", "ax", "ay", "az", "err", "stuck", "mode", "state", "why"]
MODES = ("NAIVE", "GUARDED")
STATES = ("OK", "STALE", "FAULT")
MIN_LINES = 20


class Refuse(Exception):
    pass


def parse(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read().splitlines()
    except OSError as e:
        raise Refuse("cannot open %s (%s)" % (path, e.strerror))
    if raw and raw[0].startswith("\ufeff"):
        raw[0] = raw[0][1:]
    head = "".join(raw[:50])
    if head.count("\x00") > len(head) // 4:          # a few NULs are only reset noise
        raise Refuse("the file contains NUL bytes - it looks like UTF-16. Save the log as UTF-8 "
                     "(PowerShell: | Out-File -Encoding utf8) and run again")
    d, events = [], []
    for i, ln in enumerate(raw, 1):
        ln = ln.strip()
        m = re.match(r"^(D|EVT|BOOT|SAFE|IMU),", ln)
        if not m:
            continue
        kind = m.group(1)
        if kind == "D":
            parts = ln.split(",")
            if len(parts) != 1 + len(FIELDS):
                raise Refuse("line %d: a D line needs %d fields, found %d - the line was cut or "
                             "the firmware prints a different format" % (i, len(FIELDS), len(parts) - 1))
            r = dict(zip(FIELDS, parts[1:]))
            try:
                for k in ("n", "ms", "seq", "age", "err", "stuck"):
                    r[k] = int(r[k])
            except ValueError:
                raise Refuse("line %d: n, ms, seq, age_ms, i2c_err and stuck must be whole numbers" % i)
            if r["mode"] not in MODES or r["state"] not in STATES:
                raise Refuse("line %d: mode must be NAIVE/GUARDED and state OK/STALE/FAULT" % i)
            if r["state"] == "OK" and r["ax"] == "":
                raise Refuse("line %d: labelled OK but prints no value - not a fault_guard line" % i)
            r["line"] = i
            d.append(r)
        else:
            events.append((i, kind, ln))
    if not d:
        raise Refuse("no D lines - is this the monitor log of fault_guard (or of firmware that "
                     "prints the same D lines)?")
    if len(d) < MIN_LINES:
        raise Refuse("only %d D lines; at least %d (two seconds) are needed" % (len(d), MIN_LINES))
    return d, events


def segments(d, events):
    """Split at every BOOT line (a reset restarts n and ms) and at every mode change."""
    boots = sorted(i for i, k, _ in events if k == "BOOT")
    segs, cur = [], []
    for r in d:
        if cur:
            p = cur[-1]
            reset = any(p["line"] < b < r["line"] for b in boots) or r["ms"] < p["ms"]
            if reset or r["mode"] != p["mode"]:
                segs.append(cur); cur = []
        cur.append(r)
    if cur:
        segs.append(cur)
    return segs


def episodes(seg, a):
    out, cur = [], []
    for idx, r in enumerate(seg):
        bad = r["age"] > a.stale_ms or r["stuck"] >= a.stuck_n
        if bad:
            cur.append(idx)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for ep in out:
        first = seg[ep[0]]
        if first["age"] > a.stale_ms:
            kind, t0 = "no fresh sample", first["ms"] - first["age"]
        else:
            kind, t0 = "stuck values", first["ms"] - first["stuck"] * a.sample_ms
        rows = [seg[i] for i in ep]
        ok_shown = sum(1 for r in rows if r["state"] == "OK")
        st = next((r["ms"] for r in rows if r["state"] != "OK"), None)
        ft = next((r["ms"] for r in rows if r["state"] == "FAULT"), None)
        end_ms = rows[-1]["ms"]
        after = seg[ep[-1] + 1:]
        back = next((r["ms"] for r in after if r["state"] == "OK"), None)
        res.append(dict(kind=kind, t0=t0, lines=len(rows), ok_shown=ok_shown, stale=st,
                        fault=ft, end=end_ms, back=back, open=not after,
                        err_rise=rows[-1]["err"] - (seg[ep[0] - 1]["err"] if ep[0] else rows[0]["err"])))
    return res


def report(path, a):
    d, events = parse(path)
    out = ["=== fault_report ===", "file: %s" % path,
           "D lines: %d   thresholds: stale > %d ms, stuck >= %d samples" % (len(d), a.stale_ms, a.stuck_n)]
    for i, k, ln in events:
        if k in ("BOOT", "SAFE", "IMU"):
            out.append("  line %d: %s" % (i, ln))
    safe = sum(1 for _, k, _ in events if k == "SAFE")
    if safe:
        out.append("  SAFE lines: %d (the sensor was not started)" % safe)

    total = {m: [0, 0, 0] for m in MODES}          # lines, bad lines, shown OK while bad
    for seg in segments(d, events):
        mode = seg[0]["mode"]
        eps = episodes(seg, a)
        secs = (seg[-1]["ms"] - seg[0]["ms"]) / 1000.0
        bad_lines = sum(e["lines"] for e in eps)
        ok_bad = sum(e["ok_shown"] for e in eps)
        t = total[mode]; t[0] += len(seg); t[1] += bad_lines; t[2] += ok_bad
        out.append("")
        out.append("-- %s  lines %d-%d of the file  (%d D lines, %.1f s)" %
                   (mode, seg[0]["line"], seg[-1]["line"], len(seg), secs))
        if not eps:
            out.append("   no bad data in this stretch")
        for k, e in enumerate(eps, 1):
            out.append("   episode %d: %s, data bad from ms %d" % (k, e["kind"], e["t0"]))
            out.append("      lines while bad: %d   shown as OK while bad: %d   i2c_err rose by %d"
                       % (e["lines"], e["ok_shown"], e["err_rise"]))
            out.append("      first STALE/FAULT: %s" %
                       ("+%d ms" % (e["stale"] - e["t0"]) if e["stale"] is not None else "never"))
            out.append("      first FAULT:       %s" %
                       ("+%d ms" % (e["fault"] - e["t0"]) if e["fault"] is not None else "never"))
            if e["open"]:
                out.append("      data good again:   not in this log (still bad at the end)")
            else:
                out.append("      OK again:          %s" %
                           ("+%d ms after the data came back" % (e["back"] - e["end"])
                            if e["back"] is not None else "not in this stretch"))
    out.append("")
    out.append("== summary: lines shown as OK while the data was bad ==")
    for m in MODES:
        n, b, ok = total[m]
        if n:
            out.append("   %-8s %d of %d bad lines (log had %d D lines in this mode)" % (m, ok, b, n))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("log")
    ap.add_argument("--stale-ms", type=int, default=200)
    ap.add_argument("--stuck-n", type=int, default=25)
    ap.add_argument("--sample-ms", type=int, default=20)
    a = ap.parse_args(argv)
    if a.stale_ms <= 0 or a.stuck_n <= 1 or a.sample_ms <= 0:
        print("REFUSED: --stale-ms and --sample-ms must be > 0, --stuck-n > 1")
        return 2
    try:
        print(report(a.log, a))
    except Refuse as e:
        print("REFUSED: %s" % e)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
