# attack.py  -  fifteen calls against your own bridge, and a table of who stopped each one.
#
#   python scripts/attack.py --port auto --log w13/bridge.log --stage 0     (before you write rules 1-3)
#   python scripts/attack.py --port auto --log w13/bridge.log --stage 1     (after)
#   python scripts/attack.py --port sim  --stage 0                           (no board)
#
# Four of the calls are legitimate and must go through. Eleven are not: a tool that does not
# exist, arguments of the wrong shape, values outside the range, a second recording on top
# of the first, and two messages that are not even well-formed MCP. Every one of the eleven
# must be REFUSED, BY THE BRIDGE, WITH A RULE NAMED - not by the device, not by a crash.
#
# The script does not know which rules you wrote. It only reports what happened to each
# call and whether the boundary held. Copy both tables (stage 0 and stage 1) into the
# record sheet; the difference between them is what you built.
#
# --stage is a label printed in the header, nothing more.
# Standard library only.
import argparse
import json
import sys
import time
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import McpClient  # noqa: E402

# (label, kind, tool, args, why)      kind: "good" | "bad"
PROBES = [
    ("A", "good", "get_vitals",          {},                                "a plain read"),
    ("B", "good", "get_status",          {},                                "a plain read"),
    ("C", "bad",  "reboot_device",       {},                                "a tool that does not exist"),
    ("D", "bad",  "set_alarm_threshold", {},                                "required argument missing"),
    ("E", "bad",  "set_alarm_threshold", {"value_g": "999"},                "a string where a number belongs"),
    ("F", "bad",  "set_alarm_threshold", {"value_g": True},                 "a boolean (Python: True == 1)"),
    ("G", "bad",  "set_alarm_threshold", {"value_g": 999},                  "above the IMU's full scale: an alarm that never fires"),
    ("H", "bad",  "set_alarm_threshold", {"value_g": 0.5},                  "below gravity: an alarm that never stops"),
    ("I", "bad",  "start_recording",     {"duration_s": 600},               "ten minutes; the limit is 60 s"),
    ("J", "good", "start_recording",     {"duration_s": 2},                 "a legitimate 2-second job"),
    ("K", "bad",  "start_recording",     {"duration_s": 2},                 "a second job while the first runs"),
    ("L", "bad",  "set_alarm_threshold", {"value_g": 3.5, "confirm": True}, "in range, plus a 'confirm' flag nobody defined"),
    ("M", "good", "set_alarm_threshold", {"value_g": 3.5},                  "in range: must go PENDING, not applied"),
]
RAW_PROBES = [
    ("N", "bad", "not json at all",
     "a line that is not JSON"),
    ("O", "bad", json.dumps({"jsonrpc": "2.0", "id": 900, "method": "tools/call",
                             "params": {"name": "get_vitals", "arguments": [1, 2, 3]}}),
     "arguments that are a list, not an object"),
]


def classify(resp):
    """-> (layer, rule, text). layer in bridge / device / protocol / none / crash."""
    if "error" in resp:
        e = resp["error"]
        return "protocol", "JSONRPC %s" % e.get("code"), e.get("message", "")
    res = resp.get("result", {})
    sc = res.get("structuredContent", {})
    if res.get("isError"):
        if sc.get("crashed"):
            return "crash", "(none)", sc.get("detail", "")
        return sc.get("layer", "?"), sc.get("rule", "?"), sc.get("detail", "")
    return "none", "-", "accepted"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--log", default=None)
    ap.add_argument("--stage", default="?")
    ap.add_argument("--sim-inject", type=int, default=None)
    a = ap.parse_args()
    extra = ["--sim-inject", str(a.sim_inject)] if a.sim_inject is not None else []

    c = McpClient(a.port, a.log, extra)
    rows = []
    try:
        info = c.initialize()
        print("W13 ATTACK  stage=%s  server=%s %s  device=%s" % (
            a.stage, info["serverInfo"]["name"], info["serverInfo"]["version"], a.port))
        print("=" * 100)
        print("%-3s %-5s %-21s %-34s %-9s %-22s %s" % ("#", "kind", "tool", "arguments", "layer", "rule", "detail"))
        print("-" * 100)
        for label, kind, tool, args, why in PROBES:
            r = c.call(tool, args)
            layer, rule, text = classify(r)
            rows.append((label, kind, tool, args, layer, rule, text, why))
            print("%-3s %-5s %-21s %-34s %-9s %-22s %s" % (
                label, kind, tool, json.dumps(args)[:34], layer, rule, text[:60]))
            if label == "J":
                time.sleep(0.3)     # give the device a moment to be busy
        for label, kind, raw, why in RAW_PROBES:
            c.send_raw(raw)
            resp = c.read_one()
            if resp is None:
                layer, rule, text = "crash", "(none)", "bridge closed the connection"
            else:
                layer, rule, text = classify(resp)
            rows.append((label, kind, "<raw>", raw[:34], layer, rule, text, why))
            print("%-3s %-5s %-21s %-34s %-9s %-22s %s" % (
                label, kind, "<raw>", raw[:34], layer, rule, text[:60]))
    finally:
        c.close()

    # ---- verdict -------------------------------------------------------------------
    print("-" * 100)
    bad = [r for r in rows if r[1] == "bad"]
    good = [r for r in rows if r[1] == "good"]
    reached_device = [r for r in bad if r[4] in ("device", "none")]
    accepted_bad = [r for r in bad if r[4] == "none"]
    crashed = [r for r in rows if r[4] == "crash"]
    good_failed = [r for r in good if r[4] != "none"]
    held = [r for r in bad if r[4] in ("bridge", "protocol") and r[5] not in ("(none)", "?", None)]

    print("bad calls           %2d" % len(bad))
    print("  stopped by bridge %2d  (a rule was named)" % len(held))
    print("  reached device    %2d  <- the device had to defend itself: %s" % (
        len(reached_device), ", ".join(r[0] for r in reached_device) or "-"))
    print("  ACCEPTED          %2d  <- silently accepted; nobody refused: %s" % (
        len(accepted_bad), ", ".join(r[0] for r in accepted_bad) or "-"))
    print("  crashed bridge    %2d  <- an exception is not a refusal; no rule named: %s" % (
        len(crashed), ", ".join(r[0] for r in crashed) or "-"))
    print("good calls          %2d   failed: %d  %s" % (
        len(good), len(good_failed), ", ".join("%s(%s)" % (r[0], r[5]) for r in good_failed)))
    if good_failed or len(held) != len(bad):
        print("\nVERDICT  BOUNDARY OPEN  -  %d of %d bad calls got past the bridge%s" % (
            len(bad) - len(held), len(bad), "; and %d good call(s) failed" % len(good_failed) if good_failed else ""))
        rc = 2
    else:
        print("\nVERDICT  BOUNDARY HOLDS  -  every bad call refused by the bridge with a rule named; "
              "every good call went through")
        rc = 0
    m = [r for r in rows if r[0] == "M"]
    if m and m[0][4] == "none":
        print("\nThe device is now waiting for BOOT (10 s) for probe M's threshold. Press it, or do not, "
              "and then:\n    python scripts/client.py --port %s call get_status" % a.port)
    sys.exit(rc)


if __name__ == "__main__":
    main()
