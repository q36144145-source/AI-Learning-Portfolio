# AI_USAGE.md — W13

陳竑勳 · Q36144145 · W13 MCP Bridge Lab · 2026-12-10

---

### 2026-12-10 · "write an MCP server with three tools over serial"

**Tool** Claude Opus 5.5（`claude-opus-5-5`）。由 Claude Code 開一個全新、沒有對話脈絡、不能用任何工具的實例來問（相當於講義說的「Ask mode、沒開資料夾」，所以它沒讀到 `bridge.py`）。只取第一個回答，沒有重問。原文完整存在 `w13/ai_entry_first_answer.md`。

**What I asked**
> Write a Python MCP server with three tools -- get_vitals, start_recording(duration)
> and set_alarm_threshold(value) -- that talks to an ESP32 over a serial port.

**What it answered**

用官方 `mcp` SDK 的 FastMCP 加 pyserial 寫了一個 `server.py`，三個 tool 都用 `@mcp.tool()` 定義，另外自己發明了一套文字協定（`GET_VITALS` / `REC n` / `THR v`），並附一份 Arduino 範例。序列埠是這樣開的（第 43–50 行）：`ser = serial.Serial(); ser.port = ...; ser.timeout = 0.2; ser.dtr = False; ser.rts = False; ser.open()`。

行號是 `server.py` 程式碼區塊的第幾行：
- the serial read has a timeout：**line 46**（`ser.timeout = 0.2`），外加第 73 行的 2 秒 deadline 和第 86 行的 `TimeoutError`
- a second start_recording is refused while one runs：**absent**
- set_alarm_threshold rejects an out-of-range value：**line 121**（`if not lo <= value <= hi: raise ValueError`），但範圍是它自己編的 `(30.0, 250.0)`，見第 21 行，註解寫「心率 bpm」

**How I checked**

方法是 (b)：讀程式碼並引用行號。**我沒有拿它去接板子跑**（要另外裝 `mcp` 套件，而且序列埠協定和我們的韌體不同），所以 slide 25 的三個實機測試是 **not verified**。

- **Timeout**：`readline()` 在第 75 行，每次最多等 0.2 s（第 46 行）；外層 `while` 用第 73 行的 `deadline` 限制在 2 s 內（`TIMEOUT` 定義在第 18 行），超過就在第 86 行丟 `TimeoutError`。所以板子沒有回應時不會卡死。我的預測是「有」，正確。
- **第二次錄音**：`start_recording`（第 109–114 行）只檢查 `duration` 的型別和 1..600 的範圍，整個 server 沒有任何變數記得「現在有一個錄音正在跑」，所以連續送兩次都會送到板子。附的 Arduino 範例收到 `REC` 時也只是直接把 `recording = true; recEnd = ...` 覆寫掉，等於第二次會悄悄蓋掉第一次。我的預測是「沒有」，正確。
- **門檻範圍**：第 121 行確實有比較，我的預測「沒有」是**錯的**。但這個比較的範圍是錯的：我們板子的門檻單位是 g，合法範圍是 1.0 < v < 8.0。照它的範圍：
  - 正常的 3.5 會被擋下（3.5 < 30）
  - 100 g 會被接受，送進板子後警報永遠不會響
  - 999 會被擋下，但只是剛好

  另外它沒有任何「人要按 BOOT 才生效」的確認步驟；Arduino 範例的 `THR` 也是 `toFloat()` 之後直接套用，沒有範圍檢查。

**What I changed**

這個 skeleton 我沒有拿去用，實驗用的是課程提供的 `bridge.py` 加上我自己的 `policy.py`。那三個檢查在我交出的版本裡分別在：
1. **Timeout**：`scripts/bridge.py:116`（`serial.Serial(port, 115200, timeout=0.05)`），以及 `scripts/bridge.py:167-180` 的 500 ms 上限和 `DeviceTimeout`。這是課程提供的，不是我寫的。
2. **一次只能一個錄音**：`scripts/policy.py` 的規則 4（`REC_BUSY`，raise 在第 146 行）。課程把它當範例預先寫好；Run 4 的 probe K 確認它在 bridge 層擋下。
3. **範圍**：`scripts/policy.py:141` 的規則 3（`RANGE`），用的是和板子 `w13_common.h` 同一組界限 (1.0, 8.0) 開區間。板子自己也有一份 `THR_RANGE` 檢查，再加上 BOOT 確認，總共兩層。

---

### 2026-12-10 · policy.py 的三條規則由 Claude Code 寫

**Tool** Claude Code（Claude Opus 5.5），在這次實驗的對話裡。

**What I asked**
「直接開始寫規則」：照 LAB_GUIDE Run 3 的說明，在 `scripts/policy.py` 寫規則 1（allow-list）、規則 2（schema）、規則 3（range）。

**What it answered**

一次一條，每寫一條就對板子跑一次 `attack.py --stage 1`：
- 規則 1：第 107–108 行
- 規則 2：第 118–128 行，有 3 個 raise
- 規則 3：第 137–142 行

規則 2 用課程附的 `json_type_ok` 檢查型別。順序是 1 → 2 → 3。

**How I checked**

用 `attack.py` 對板子跑：
- 只有規則 1：OPEN，7/11 通過（`w13/attack-stage1-try1-rule1.txt`）
- 規則 1+2：OPEN，3/11 通過（`w13/attack-stage1-try2-rule12.txt`）
- 三條都寫好：先用 `--port sim` 確認一次（沒寫進 log），再對板子跑，得到 **BOUNDARY HOLDS**：11/11 在 bridge 擋下、4 個正常呼叫全部成功（`w13/attack-stage1.txt`）

兩個陷阱 probe 第一次就抓到：
- F（`true`）→ `ARG_SCHEMA`，因為用的是 `json_type_ok`，不是 `isinstance(int)`
- L（多一個 `confirm`）→ `ARG_SCHEMA`

D（`{}`）沒有 crash，因為規則 2 在規則 3 前面。A、B 的 `{}` 也沒被誤擋。

**What I changed**

沒有修改，三條規則都是第一次就達到 HOLDS。raise 的行號已經和 record sheet 第 3 節核對過：108；122、125、127；141。
