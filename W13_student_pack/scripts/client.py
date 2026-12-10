# client.py  -  a minimal MCP client over stdio. Starts bridge.py as a child, speaks
#               JSON-RPC to it, prints what comes back. Nothing in here decides anything:
#               it asks, and reports the answer, which is all an MCP client is.
#
#   python scripts/client.py --port sim  list
#   python scripts/client.py --port auto call get_vitals
#   python scripts/client.py --port auto call set_alarm_threshold value_g=3.5
#   python scripts/client.py --port auto call start_recording duration_s=5
#   python scripts/client.py --port auto call get_status
#
# Arguments are key=value; the value is parsed as JSON when it can be (3.5 -> number,
# true -> boolean, "999" -> the string 999) and kept as a string otherwise.
#
# attack.py, agent_sim.py and latency.py import McpClient from here.
# Standard library only.
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BRIDGE = os.path.join(HERE, "bridge.py")


class BridgeGone(Exception):
    """bridge.py is no longer there to answer. It said why on stderr before it went."""


class McpClient(object):
    def __init__(self, port, log=None, extra_args=(), protocol="2025-03-26"):
        cmd = [sys.executable, BRIDGE, "--port", port]
        if log:
            cmd += ["--log", log]
        cmd += list(extra_args)
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=None, text=True, encoding="utf-8", bufsize=1)
        self.next_id = 0
        self.protocol = protocol
        self.server_info = None

    # ---- wire --------------------------------------------------------------------
    def send_raw(self, text):
        """Send one line exactly as given (used to send a deliberately bad message)."""
        self.proc.stdin.write(text.rstrip("\n") + "\n")
        self.proc.stdin.flush()

    def read_one(self, timeout_s=15.0):
        """The next JSON line the server writes, or None if it closed."""
        line = self.proc.stdout.readline()
        if not line:
            return None
        return json.loads(line)

    def request(self, method, params=None):
        self.next_id += 1
        rid = self.next_id
        msg = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            msg["params"] = params
        self.send_raw(json.dumps(msg))
        while True:
            resp = self.read_one()
            if resp is None:
                rc = self.proc.wait(timeout=5)
                raise BridgeGone("bridge.py exited with code %s before answering %s - its own message "
                                 "is printed above this line" % (rc, method))
            if resp.get("id") == rid:
                return resp

    def notify(self, method, params=None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.send_raw(json.dumps(msg))

    # ---- MCP ---------------------------------------------------------------------
    def initialize(self):
        r = self.request("initialize", {"protocolVersion": self.protocol,
                                        "capabilities": {},
                                        "clientInfo": {"name": "w13-client", "version": "1"}})
        if "error" in r:
            raise RuntimeError("initialize failed: %s" % r["error"])
        self.server_info = r["result"]
        self.notify("notifications/initialized")
        return r["result"]

    def list_tools(self):
        r = self.request("tools/list", {})
        if "error" in r:
            raise RuntimeError("tools/list failed: %s" % r["error"])
        return r["result"]["tools"]

    def call(self, name, arguments=None):
        """Returns the full JSON-RPC response (so a protocol error is visible too)."""
        t0 = time.perf_counter_ns()
        r = self.request("tools/call", {"name": name, "arguments": arguments if arguments is not None else {}})
        r["_client_rtt_us"] = (time.perf_counter_ns() - t0) / 1000.0
        return r

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


# ---- describing a response in one line, the same way everywhere ---------------------
def describe(resp):
    """'ok ...' | 'REFUSED by bridge rule=...' | 'REFUSED by device rule=...' | 'CRASH ...' | 'PROTOCOL ERROR ...'"""
    if "error" in resp:
        e = resp["error"]
        return "PROTOCOL ERROR %s %s" % (e.get("code"), e.get("message"))
    res = resp.get("result", {})
    sc = res.get("structuredContent", {})
    if res.get("isError"):
        if sc.get("crashed"):
            return "CRASH (no rule) %s" % sc.get("detail")
        return "REFUSED by %s rule=%s  %s" % (sc.get("layer"), sc.get("rule"), sc.get("detail"))
    return "ok " + json.dumps(sc, sort_keys=True)


def parse_kv(items):
    args = {}
    for it in items:
        if "=" not in it:
            sys.exit("argument %r is not key=value" % it)
        k, v = it.split("=", 1)
        try:
            args[k] = json.loads(v)
        except ValueError:
            args[k] = v
    return args


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--log", default=None)
    ap.add_argument("--sim-inject", type=int, default=None)
    ap.add_argument("--sim-boot-after", type=float, default=None)
    ap.add_argument("what", choices=("list", "call", "raw"))
    ap.add_argument("rest", nargs="*")
    a = ap.parse_args()
    extra = []
    if a.sim_inject is not None:
        extra += ["--sim-inject", str(a.sim_inject)]
    if a.sim_boot_after is not None:
        extra += ["--sim-boot-after", str(a.sim_boot_after)]
    c = McpClient(a.port, a.log, extra)
    try:
        try:
            info = c.initialize()
        except BridgeGone as e:
            print("client  %s" % e)
            sys.exit(2)
        print("server  %s %s  protocol %s" % (info["serverInfo"]["name"], info["serverInfo"]["version"],
                                              info["protocolVersion"]))
        if a.what == "list":
            for t in c.list_tools():
                print("\n%s" % t["name"])
                print("   %s" % t["description"])
                print("   inputSchema: %s" % json.dumps(t["inputSchema"]))
        elif a.what == "call":
            if not a.rest:
                sys.exit("call needs a tool name")
            name, args = a.rest[0], parse_kv(a.rest[1:])
            r = c.call(name, args)
            print("call    %s %s" % (name, json.dumps(args)))
            print("result  %s" % describe(r))
            print("rtt     %.0f us (client-measured, whole round trip)" % r["_client_rtt_us"])
            sys.exit(0 if describe(r).startswith("ok") else 2)
        elif a.what == "raw":
            if not a.rest:
                sys.exit("raw needs one JSON-RPC message as a single argument")
            c.send_raw(a.rest[0])
            print("sent    %s" % a.rest[0])
            print("got     %s" % json.dumps(c.read_one()))
    finally:
        c.close()


if __name__ == "__main__":
    main()
