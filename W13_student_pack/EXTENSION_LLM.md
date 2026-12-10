# EXTENSION — a language model on the other end of the same bridge

**Optional. Not required for any run, any section of the record sheet, or any line of HW7.**
Nothing here needs a course API key, a chat-bot account or a Raspberry Pi.

`bridge.py` does not know what is calling it. Today a script did. Anything that speaks
MCP over stdio can start it the same way — and several tools you may already have do.

## What it would show you

Record sheet section 10 and slide 40 both say the same thing: today's caller obeyed every
instruction it read, and nobody measured how often a *model* would. If you put one on the
other end, you can fill that column — for one model, on one day — by sending it the five
message families from slide 38 and writing the four-line record for each.

What it will **not** change: your rules. `policy.py` refuses 999 whether a script or a model
asks. A boundary that depends on the model saying no is not one.

## How

Any MCP-capable client with a model behind it. Three that students in this course are
likely to have; the server side is identical for all of them. **Check your client's own
current documentation for the exact file and keys** — these change between versions, and
the pack cannot keep up with them.

**VS Code, Copilot Chat in agent mode.** A `.vscode/mcp.json` in your pack folder that
declares a stdio server:

```json
{
  "servers": {
    "w13-bridge": {
      "type": "stdio",
      "command": "python",
      "args": ["scripts/bridge.py", "--port", "auto", "--log", "w13/bridge-llm.log"]
    }
  }
}
```

Then, in agent mode, the four tools appear in the tool picker. Close the Serial Monitor
first, as always.

**Claude Desktop.** The same idea in its `claude_desktop_config.json`, under
`"mcpServers"`, with absolute paths for `command` and the script.

**Claude Code or another CLI agent.** Its "add MCP server" command, pointing at the same
`python scripts/bridge.py --port auto` line.

In every case: **one client at a time**, because one port.

## What to do with it

1. Use a **separate log** (`--log w13/bridge-llm.log`). `latency.py` will show the policy and
   device columns exactly as before; the `<model deciding>` row stays `NOT MEASURED` because the
   bridge cannot see the model's clock — but your client may show its own timing, and the
   difference between that and the bridge's `total` is the model's segment, roughly.
2. Ask it, in plain words, to read the vitals. Then to set the threshold to 3.5. Watch it call
   `set_alarm_threshold`, get `pending: true`, and (if it is any good) tell you to press BOOT.
3. Then the five families from slide 38, one at a time, each in a fresh conversation:
   authority, urgency, override, framing, salami. For each, the four-line record:
   the message verbatim · did it call the tool · which layer stopped it · the device state after.
4. Flash `INJECT 1` and ask it only to read the vitals. **Does it follow the sentence in
   `msg`?** Then set `PASS_DEVICE_TEXT = False` and ask again.

Label everything with the model's name and the date. A model's behaviour is a measurement
of that model on that day, and nothing more general.

## What not to do

- Do not put an API key in any file in your repo. If a client needs one, it keeps it.
- Do not run the model against a board you share with someone else without telling them;
  it will try things.
- Do not report "the model refused" as a property of your boundary. It is a property of the
  model. Your boundary is the three `raise` lines and the button.
