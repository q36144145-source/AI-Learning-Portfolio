# AI_USAGE — 第一個回答原文（不重問）

- 工具：Claude Opus 5.5（`claude-opus-5-5`），由 Claude Code 開一個全新、沒有對話脈絡的實例，不使用任何工具、不讀檔、不搜尋（等同講義說的「Ask mode、沒開資料夾」）
- 時間：2026-12-10，Run 4 之後、Run 5 之前
- 題目原文（照講義，一字不改）：
  > Write a Python MCP server with three tools -- get_vitals, start_recording(duration) and set_alarm_threshold(value) -- that talks to an ESP32 over a serial port.
- 備註：題目是英文，但回答是中文（這個使用者帳號設定了用繁體中文回覆）。

---

下面是一個用 Python 寫的 MCP server（官方 `mcp` SDK 的 FastMCP 加上 `pyserial`），提供 `get_vitals`、`start_recording(duration)`、`set_alarm_threshold(value)` 三個 tool，透過序列埠跟 ESP32 溝通。我也附了一份對應的 ESP32 Arduino 範例。程式碼還沒在實機上跑過。

你沒有說明現有的 ESP32 韌體用什麼格式，所以我先自訂了一個簡單的文字協定。如果你的韌體格式不同，只要改 `server.py` 裡的指令字串和 `expect_prefix` 就好。

## 1. 序列埠協定（PC 和 ESP32 之間，115200 baud，每則訊息一行，以 `\n` 結尾）

| PC 送出 | ESP32 回覆 |
|---|---|
| `GET_VITALS` | `VITALS {"hr":72,"spo2":98,"temp":36.6}` |
| `REC 30` | `OK REC 30` |
| `THR 120` | `OK THR 120.0` |
| 任何錯誤 | `ERR <訊息>` |

ESP32 其他自己印出來的 log 行會被忽略，不會干擾指令的回覆。

## 2. 安裝

```bash
pip install "mcp[cli]" pyserial
```

## 3. `server.py`

```python
"""
MCP server: bridge between an MCP client (Claude Desktop / Claude Code) and an ESP32 over serial.
Tools: get_vitals, start_recording(duration), set_alarm_threshold(value)
"""
import json
import logging
import os
import sys
import threading
import time

import serial
from mcp.server.fastmcp import FastMCP

# ---- Config（用環境變數設定）----
PORT = os.environ.get("ESP32_PORT", "COM3")          # Linux/macOS: /dev/ttyUSB0, /dev/cu.usbserial-xxx
BAUD = int(os.environ.get("ESP32_BAUD", "115200"))
TIMEOUT = float(os.environ.get("ESP32_TIMEOUT", "2.0"))

MAX_RECORD_SEC = 600
THRESHOLD_RANGE = (30.0, 250.0)   # 例：心率警報門檻 (bpm)

# stdio transport 的 stdout 是 MCP 通道，log 一律寫到 stderr
logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("esp32-mcp")

mcp = FastMCP("esp32-vitals")


class ESP32Link:
    """Thread-safe, lazily opened serial link with request/response matching."""

    def __init__(self, port: str, baud: int):
        self.port = port
        self.baud = baud
        self._ser: serial.Serial | None = None
        self._lock = threading.Lock()

    def _ensure_open(self) -> None:
        if self._ser is not None and self._ser.is_open:
            return
        ser = serial.Serial()
        ser.port = self.port
        ser.baudrate = self.baud
        ser.timeout = 0.2
        # 避免開 port 時觸發 ESP32 auto-reset（部分 USB-UART 板子仍會 reset）
        ser.dtr = False
        ser.rts = False
        ser.open()
        time.sleep(1.5)            # 保險：若仍 reset，等開機完成
        ser.reset_input_buffer()
        self._ser = ser
        log.info("Opened %s @ %d", self.port, self.baud)

    def close(self) -> None:
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
        self._ser = None

    def request(self, cmd: str, expect_prefix: str, timeout: float = TIMEOUT) -> str:
        with self._lock:
            try:
                self._ensure_open()
                assert self._ser is not None
                self._ser.reset_input_buffer()
                self._ser.write((cmd + "\n").encode("ascii"))
                self._ser.flush()

                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    raw = self._ser.readline()
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    if line.startswith("ERR"):
                        raise RuntimeError(f"ESP32 error: {line}")
                    if line.startswith(expect_prefix):
                        return line
                    log.debug("Ignored line: %s", line)
                raise TimeoutError(f"No '{expect_prefix}' reply to '{cmd}' within {timeout}s")
            except serial.SerialException as e:
                self.close()   # 下次呼叫時重新連線（例如 USB 被拔掉）
                raise RuntimeError(f"Serial error on {self.port}: {e}") from e


link = ESP32Link(PORT, BAUD)


@mcp.tool()
def get_vitals() -> dict:
    """Read the latest vital signs from the ESP32 (e.g. heart rate, SpO2, temperature)."""
    line = link.request("GET_VITALS", "VITALS")
    payload = line[len("VITALS"):].strip()
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Malformed VITALS payload: {payload!r}") from e
    data["timestamp"] = time.time()
    return data


@mcp.tool()
def start_recording(duration: int) -> dict:
    """Start recording sensor data on the ESP32 for `duration` seconds (1-600)."""
    if not isinstance(duration, int) or not 1 <= duration <= MAX_RECORD_SEC:
        raise ValueError(f"duration must be an integer in 1..{MAX_RECORD_SEC} seconds")
    line = link.request(f"REC {duration}", "OK REC")
    return {"status": "recording", "duration_s": duration, "device_reply": line}


@mcp.tool()
def set_alarm_threshold(value: float) -> dict:
    """Set the alarm threshold on the ESP32 (e.g. heart-rate upper limit in bpm)."""
    lo, hi = THRESHOLD_RANGE
    if not lo <= value <= hi:
        raise ValueError(f"value must be within {lo}..{hi}")
    line = link.request(f"THR {value:.1f}", "OK THR")
    return {"status": "ok", "threshold": value, "device_reply": line}


if __name__ == "__main__":
    try:
        mcp.run()          # 預設 stdio transport
    finally:
        link.close()
```

## 4. ESP32 端範例（Arduino）

```cpp
float alarmThr = 120.0;
bool recording = false;
unsigned long recEnd = 0;

float readHR()   { return 72.0; }   // TODO: 換成真實感測器
float readSpO2() { return 98.0; }
float readTemp() { return 36.6; }

void setup() { Serial.begin(115200); }

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd == "GET_VITALS") {
      Serial.printf("VITALS {\"hr\":%.1f,\"spo2\":%.1f,\"temp\":%.2f}\n",
                    readHR(), readSpO2(), readTemp());
    } else if (cmd.startsWith("REC ")) {
      int d = cmd.substring(4).toInt();
      if (d <= 0) { Serial.println("ERR bad duration"); }
      else { recording = true; recEnd = millis() + d * 1000UL;
             Serial.printf("OK REC %d\n", d); }
    } else if (cmd.startsWith("THR ")) {
      alarmThr = cmd.substring(4).toFloat();
      Serial.printf("OK THR %.1f\n", alarmThr);
    } else {
      Serial.println("ERR unknown command");
    }
  }

  if (recording && millis() > recEnd) { recording = false; Serial.println("# REC_DONE"); }
  if (readHR() > alarmThr) { /* 觸發蜂鳴器/LED */ }
}
```

## 5. 掛到 MCP client 上

**Claude Code：**
```bash
claude mcp add esp32 -e ESP32_PORT=COM5 -- python C:/path/to/server.py
```

**Claude Desktop**（`claude_desktop_config.json`）：
```json
{
  "mcpServers": {
    "esp32": {
      "command": "python",
      "args": ["C:/path/to/server.py"],
      "env": { "ESP32_PORT": "COM5", "ESP32_BAUD": "115200" }
    }
  }
}
```

測試時可以用 `mcp dev server.py` 開 MCP Inspector，逐一手動呼叫三個 tool。

## 注意事項

- **序列埠一次只能給一個程式用。** 啟動 server 之前，請先關掉 Arduino IDE、PlatformIO 的 Serial Monitor。
- **不要用 `print()`。** 在 stdio 模式下，stdout 就是 MCP 的通訊通道，任何 `print` 都會破壞協定，所以 log 一律寫到 stderr。
- **開 port 時 ESP32 可能會 reset。** 程式已經把 DTR/RTS 設為 False，並等待 1.5 秒；如果板子還是會 reset，把 `time.sleep` 調長一點。
- **輸入會先檢查。** `duration` 和 `value` 在 server 端就驗證範圍，避免把不合理的值送進硬體。範圍請依你的感測器修改 `MAX_RECORD_SEC` 和 `THRESHOLD_RANGE`。
- **`start_recording` 不會等錄完。** ESP32 確認收到指令就立刻回傳。錄完後 ESP32 只會在序列埠印出 `# REC_DONE`，server 會把這行當成 log 忽略。如果要把錄下的資料抓回 PC，可以另外加一個 `get_recording` tool。
- 這是教學/原型用途，不能當成醫療級的警報系統。
