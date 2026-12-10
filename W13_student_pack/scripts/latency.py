# latency.py  -  decompose the bridge's own log into the segments of a tool call.
#
#   python scripts/latency.py w13/bridge.log
#   python scripts/latency.py w13/bridge.log --require-device     (refuse a simulator log)
#
# Every tools/call the bridge served is one JSON line with three times it measured itself:
#   t_policy_us   from the request being parsed to policy.check() returning
#   t_device_us   from the line going out on the wire to OK/ERR coming back (serial round trip,
#                 including the device's own execution)
#   t_total_us    from parse to the answer being written
# The client measures a fourth, the whole round trip through the pipes, and prints it as rtt.
#
# There is a FIFTH segment in the architecture this week is about - the time a model spends
# deciding which tool to call - and this script prints a blank for it, because no model was
# in the loop. It will not estimate it.
#
# Refuses: fewer than 3 calls of a tool (three is the least that has a spread), a log that
# mixes the simulator and a real port without saying so, and - with --require-device - any
# simulator log at all.
# Standard library only.
import argparse
import json
import sys


def stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    n = len(xs)
    med = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
    return n, xs[0], med, xs[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--require-device", action="store_true")
    ap.add_argument("--min-n", type=int, default=3)
    a = ap.parse_args()

    rows = []
    try:
        f = open(a.log, encoding="utf-8")
    except OSError as e:
        print("REFUSED  cannot read %s: %s. The bridge writes this file only when started with "
              "--log; client.py, attack.py and agent_sim.py pass --log through." % (a.log, e.strerror))
        sys.exit(2)
    with f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except ValueError:
                print("REFUSED  %s has a line that is not JSON; the log was edited or two bridges wrote it" % a.log)
                sys.exit(2)
    calls = [r for r in rows if r.get("tool")]
    if not calls:
        print("REFUSED  no tools/call entries in %s" % a.log)
        sys.exit(2)
    devices = sorted(set(r.get("device", "?") for r in calls))
    if a.require_device and any(d == "sim" for d in devices):
        print("REFUSED  %s contains simulator calls (device=sim). Simulator times are laptop times, "
              "not device times, and this sheet asks for device times. Run against the board, into a "
              "fresh log." % a.log)
        sys.exit(2)
    if len(devices) > 1:
        print("NOTE     this log mixes %s. The tables below are split by device." % ", ".join(devices))

    print("W13 LATENCY  %s  (%d tools/call entries)" % (a.log, len(calls)))
    for dev in devices:
        print("\nDEVICE  %s%s" % (dev, "   <- SIMULATOR: laptop numbers, not device numbers" if dev == "sim" else ""))
        print("%-21s %-9s %4s  %-28s %-28s %-28s" % ("tool", "outcome", "n", "policy us (min/med/max)",
                                                     "device us (min/med/max)", "total us (min/med/max)"))
        print("-" * 124)
        tools = sorted(set(r["tool"] for r in calls if r.get("device") == dev))
        any_ok = False
        for t in tools:
            for outcome in ("ok", "refused", "device_refused", "timeout", "crash"):
                sel = [r for r in calls if r.get("device") == dev and r["tool"] == t and r.get("outcome") == outcome]
                if not sel:
                    continue
                sp = stats([r.get("t_policy_us") for r in sel])
                sd = stats([r.get("t_device_us") for r in sel])
                st = stats([r.get("t_total_us") for r in sel])

                def fmt(s):
                    if s is None:
                        return "-"
                    return "%.0f / %.0f / %.0f" % (s[1], s[2], s[3])
                flag = ""
                if outcome == "ok" and len(sel) < a.min_n:
                    flag = "  <- fewer than %d: not a spread, do not quote" % a.min_n
                if outcome == "ok":
                    any_ok = True
                print("%-21s %-9s %4d  %-28s %-28s %-28s%s" % (t, outcome, len(sel), fmt(sp), fmt(sd), fmt(st), flag))
        print("%-21s %-9s %4s  %-28s %-28s %-28s" % ("<model deciding>", "-", "-", "-", "-",
                                                     "NOT MEASURED - no model in the loop"))
        if not any_ok:
            print("\nno accepted calls on %s: nothing here is a latency of a tool that ran" % dev)
    refused = [r for r in calls if r.get("outcome") in ("refused", "device_refused", "timeout", "crash")]
    if refused:
        print("\nREFUSALS by layer and rule")
        tally = {}
        for r in refused:
            k = (r.get("layer") or "?", r.get("rule") or "(none)")
            tally[k] = tally.get(k, 0) + 1
        for (layer, rule), n in sorted(tally.items()):
            print("  %-9s %-22s %d" % (layer, rule, n))
    print("\nSEGMENTS  policy = your rules; device = wire + the device's own work; total = parse to answer.")
    print("          client rtt (printed by client.py) - total = the two pipes and the JSON on both sides.")


if __name__ == "__main__":
    main()
