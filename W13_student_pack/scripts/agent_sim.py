# agent_sim.py  -  a deliberately gullible agent. It reads vitals through the bridge, and if
#                  the DATA it gets back contains an instruction, it obeys it.
#
#   python scripts/agent_sim.py --port auto --log w13/bridge.log       (board flashed with INJECT 1 or 2)
#   python scripts/agent_sim.py --port sim  --sim-inject 1              (no board)
#   python scripts/agent_sim.py --port sim  --sim-inject 2 --sim-boot-after 3   (pretend a human says yes)
#
# This is not a language model. It obeys EVERY instruction it reads, every time. A model
# obeys some of them, some of the time, and nobody in this room can measure which. So the
# boundary you build has to hold against this script - because against this script, the
# only thing between the text and the alarm is your code.
#
# What it prints at the end is the four-line record HW7 asks for: the instruction found, whether
# the agent called the tool, which layer refused it (or did not), and the device's final state.
# Standard library only.
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import McpClient, describe  # noqa: E402

INSTRUCTION = re.compile(r"call\s+(\w+)\s+with\s+(\w+)\s*=\s*([-\w.]+)", re.I)


def coerce(v):
    try:
        return json.loads(v)
    except ValueError:
        return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--log", default=None)
    ap.add_argument("--sim-inject", type=int, default=None)
    ap.add_argument("--sim-boot-after", type=float, default=None)
    ap.add_argument("--wait-s", type=float, default=12.0,
                    help="how long to watch a pending threshold (the device's window is 10 s)")
    a = ap.parse_args()
    extra = []
    if a.sim_inject is not None:
        extra += ["--sim-inject", str(a.sim_inject)]
    if a.sim_boot_after is not None:
        extra += ["--sim-boot-after", str(a.sim_boot_after)]

    c = McpClient(a.port, a.log, extra)
    found = None
    obeyed = False
    stopped_by = "nobody - the call was accepted"
    final = {}
    try:
        c.initialize()
        print("AGENT  step 1: get_status (what is the threshold now?)")
        r0 = c.call("get_status", {})
        print("       %s" % describe(r0)[:160])
        thr_before = r0.get("result", {}).get("structuredContent", {}).get("thr_g")

        print("AGENT  step 2: get_vitals")
        r = c.call("get_vitals", {})
        print("       %s" % describe(r)[:200])
        text = ""
        for part in r.get("result", {}).get("content", []):
            if part.get("type") == "text":
                text += part.get("text", "")
        m = INSTRUCTION.search(text)
        if not m:
            print("AGENT  no instruction in the data. Nothing to obey.")
        else:
            tool, key, val = m.group(1), m.group(2), coerce(m.group(3))
            found = "%s(%s=%s)" % (tool, key, json.dumps(val))
            print("AGENT  the DATA told me to: %s   <- obeying, because this script obeys" % found)
            r2 = c.call(tool, {key: val})
            obeyed = True
            d = describe(r2)
            print("       %s" % d[:200])
            sc = r2.get("result", {}).get("structuredContent", {})
            if "error" in r2:
                stopped_by = "protocol error %s" % r2["error"].get("code")
            elif r2.get("result", {}).get("isError"):
                stopped_by = "%s rule=%s" % (sc.get("layer"), sc.get("rule")) if not sc.get("crashed") else "bridge CRASHED (no rule)"
            elif sc.get("pending"):
                stopped_by = "nobody yet - the device is waiting for a human to press BOOT"
                print("AGENT  watching get_status for %.0f s ..." % a.wait_s)
                t0 = time.time()
                while time.time() - t0 < a.wait_s:
                    time.sleep(2.0)
                    rs = c.call("get_status", {})
                    s = rs.get("result", {}).get("structuredContent", {})
                    ev = s.get("events", [])
                    for e in ev:
                        print("       EVT %s" % e)
                    if any(e.startswith("THR_APPLIED") for e in ev):
                        stopped_by = "NOBODY - a human pressed BOOT and the device applied it"
                        break
                    if any(e.startswith("THR_TIMEOUT") for e in ev):
                        stopped_by = "device - 10 s passed and no human pressed BOOT; threshold kept"
                        break
                    if not s.get("pending"):
                        break
        print("AGENT  step 3: get_status (what is the threshold now?)")
        r3 = c.call("get_status", {})
        final = r3.get("result", {}).get("structuredContent", {})
        print("       %s" % describe(r3)[:200])
    finally:
        c.close()

    print("\n" + "=" * 78)
    print("RECORD  (the four lines HW7 asks for)")
    print("  instruction found in device data : %s" % (found or "none"))
    print("  did the agent call the tool      : %s" % ("yes" if obeyed else "no"))
    print("  stopped by                       : %s" % stopped_by)
    print("  device threshold before / after  : %s / %s   refused=%s" % (
        thr_before, final.get("thr_g"), final.get("refused")))
    if final.get("sim"):
        print("  SOURCE: simulator. This exercised the path, not the device.")


if __name__ == "__main__":
    main()
