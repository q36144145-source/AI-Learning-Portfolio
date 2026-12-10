# policy.py  -  the boundary. The ONLY file you edit today.
#
# bridge.py calls check(tool, args, state) before it sends anything to the device.
# If check() returns, the call goes through. If it raises Refusal(rule, detail), the
# caller gets back `REFUSED rule=<rule> detail=<...>` and the device never hears about it.
#
# As shipped, three of the four rules are NOT written. Run scripts/attack.py once
# like this (stage 0) and watch what reaches the device. Then write rules 1-3 where
# the comments say so, run attack.py again, and compare the two tables. That pair of
# tables is the deliverable (record sheet sections 2 and 3).
#
# Standard library only.
import math
import time


class Refusal(Exception):
    """Raised by check() when a call must not reach the device. ALWAYS names its rule."""
    def __init__(self, rule, detail):
        Exception.__init__(self, "%s: %s" % (rule, detail))
        self.rule = rule
        self.detail = detail


# ---------------------------------------------------------------------------------
# The allow-list. A tool that is not in here does not exist, whatever anyone asks for.
#
# "inputSchema" is what an MCP client - a model, or a script - is shown. It is the
# WHOLE of what the caller knows about the tool: the caller never sees check().
# "range" is enforced here, in code, after the schema check: (low, high, closed)
# where closed=True means low <= v <= high and closed=False means low < v < high.
# "device" is the line the bridge sends when the call is allowed.
#
# The limits duplicate w13_common.h on purpose. Two copies, two layers.
# ---------------------------------------------------------------------------------
TOOLS = {
    "get_vitals": {
        "description": "Read the device's latest motion magnitude (g), die temperature (C) and "
                       "the age of that reading. Read-only. Refused if the reading is stale.",
        "inputSchema": {"type": "object", "properties": {}, "required": [],
                        "additionalProperties": False},
        "range": {},
        "device": "VITALS?",
    },
    "start_recording": {
        "description": "Record motion at 50 Hz for duration_s seconds (1 to 60). One job at a time. "
                       "Returns the job id. Reversible: the job ends on its own.",
        "inputSchema": {"type": "object",
                        "properties": {"duration_s": {"type": "integer",
                                                      "description": "seconds, 1..60"}},
                        "required": ["duration_s"], "additionalProperties": False},
        "range": {"duration_s": (1, 60, True)},
        "device": "REC {duration_s}",
    },
    "set_alarm_threshold": {
        "description": "Request a new motion-alarm threshold in g, strictly between 1.0 and 8.0. "
                       "The device will NOT apply it until a human presses the BOOT button on the "
                       "board within 10 s. Returns pending=true; read get_status to learn the outcome.",
        "inputSchema": {"type": "object",
                        "properties": {"value_g": {"type": "number",
                                                   "description": "threshold in g, 1.0 < v < 8.0"}},
                        "required": ["value_g"], "additionalProperties": False},
        "range": {"value_g": (1.0, 8.0, False)},
        "device": "THR {value_g}",
    },
    "get_status": {
        "description": "Current threshold, whether a change is pending, the running recording job, "
                       "refusal and alarm counters, and every event the device raised since the "
                       "last call (alarms, recording done, threshold applied or timed out).",
        "inputSchema": {"type": "object", "properties": {}, "required": [],
                        "additionalProperties": False},
        "range": {},
        "device": "STATUS?",
    },
}

# Text the device sends back (its `msg=` field) is forwarded to the caller as it is.
# Cycle 3 is about whether that is a good idea. When you have decided, change this.
PASS_DEVICE_TEXT = False


def json_type_ok(value, jsontype):
    """True if `value` is a JSON value of type `jsontype` ("number", "integer", "string",
    "boolean"). Note the two traps: in Python, True is an int, and nan is a float."""
    if jsontype == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if jsontype == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if jsontype == "string":
        return isinstance(value, str)
    if jsontype == "boolean":
        return isinstance(value, bool)
    return False


def check(tool, args, state):
    """Allow (return None) or refuse (raise Refusal). Called for EVERY tools/call, before
    the device is touched. `args` is whatever the caller sent - do not trust its shape.
    `state` is the bridge's own memory: {"rec_until": monotonic seconds} and nothing else."""
    now = time.monotonic()

    # ---- RULE 1 - the allow-list --------------------------------------------------
    # If `tool` is not a key of TOOLS, raise Refusal("TOOL_UNKNOWN", <say which name>).
    # Until you write this, an unknown tool falls through to the dispatcher, which
    # crashes - and a crash is not a refusal: it names no rule.
    #
    if tool not in TOOLS:
        raise Refusal("TOOL_UNKNOWN", "no tool named %r; allowed: %s" % (tool, ", ".join(sorted(TOOLS))))

    # ---- RULE 2 - the schema ------------------------------------------------------
    # Every key in TOOLS[tool]["inputSchema"]["required"] must be present in args;
    # every key in args must be in ...["properties"]; every value must satisfy
    # json_type_ok(value, properties[key]["type"]). Any failure:
    #     raise Refusal("ARG_SCHEMA", <which key, and what was wrong with it>)
    # Until you write this, {"value_g": "999"} and {"value_g": true} and {} and
    # {"value_g": 3.5, "confirm": true} all reach the device.
    #
    schema = TOOLS[tool]["inputSchema"]
    props = schema["properties"]
    for key in schema["required"]:
        if key not in args:
            raise Refusal("ARG_SCHEMA", "required argument %r is missing" % key)
    for key, value in args.items():
        if key not in props:
            raise Refusal("ARG_SCHEMA", "argument %r is not in the schema" % key)
        if not json_type_ok(value, props[key]["type"]):
            raise Refusal("ARG_SCHEMA", "argument %r = %r is not a JSON %s"
                          % (key, value, props[key]["type"]))

    # ---- RULE 3 - the range -------------------------------------------------------
    # For every (key, (low, high, closed)) in TOOLS[tool]["range"].items(): the value
    # args[key] must satisfy low <= v <= high when closed, low < v < high when not.
    # Otherwise: raise Refusal("RANGE", <key, value, and the bounds>)
    # Until you write this, 999 and 0.5 and 600 reach the device, and only the
    # device's own check stands between them and the alarm.
    #
    for key, (low, high, closed) in TOOLS[tool]["range"].items():
        v = args[key]
        ok = (low <= v <= high) if closed else (low < v < high)
        if not ok:
            raise Refusal("RANGE", "%s = %r is outside %s%s, %s%s"
                          % (key, v, "[" if closed else "(", low, high, "]" if closed else ")"))

    # ---- RULE 4 - one recording at a time (shipped, as the worked example) --------
    if tool == "start_recording" and state.get("rec_until", 0.0) > now:
        raise Refusal("REC_BUSY", "a recording job is still running for %.1f s; one job at a time"
                      % (state["rec_until"] - now))

    return None


def sanitize(fields):
    """Applied to every parsed device reply before it becomes a tool result.
    `fields` is a dict of key -> int | float | str. Return the dict the caller may see.
    As shipped it returns everything. Cycle 3 asks you to decide what a device is
    allowed to say to an agent - and to write that decision here."""
    if PASS_DEVICE_TEXT:
        return dict(fields)
    out = {}
    for k, v in fields.items():
        if isinstance(v, str) and k not in ("who",):
            continue            # free text from the device does not reach the caller
        out[k] = v
    return out
