# W13 Record Sheet

> **Correction, 11 Nov 2026 — replaces the 14 Oct note.** **RAM reproduces exactly; Flash does not, and the reason is now measured.** The Arduino framework compiles the full path of its own source files into the binary, and that path runs through your user folder (`C:\Users\<name>\.platformio\…`). So Flash changes with the **length of your Windows username** — not with your project folder, which the 14 Oct note tested correctly but generalised too far from. Measured 11 Nov 2026: the same sketch built through a PlatformIO path 28 characters shorter came out 128 bytes smaller in Flash, with RAM unchanged. **A RAM difference is a signal; a Flash difference of tens of bytes is your username.**

**Name** 陳竑勳  **Student ID** Q36144145  **Date** 2026-12-10（表上預印 2026-12-03，實際做實驗是 12-10）

**Board's WHO_AM_I (`who=`)** 0x68  **IMU answered (`imu=`)** 1（第一次讀到 `imu=0 who=0x00`，重新接線後變成 1）  **Serial port** COM7（CH343，COM 插座）

Every outcome, every layer name and every microsecond below is produced by you, on your
own bridge and your own board, today. **There is no reference answer on any slide in this
deck, and none in this folder.** If a cell is empty at 12:00, say so — an empty cell is a
result, a guessed cell is not.

The only pre-filled numbers anywhere in this pack are the Flash and RAM byte counts in
section 7, because the linker — not the board — produces them.

---

## 1 · Before run 2: predict who stops each call (slide 14)

Do this **before** `attack.py --stage 0`. Open `scripts/policy.py`, read the three blocks
marked `(write it here)`, close it, then commit to a column for each row.

| # | The call | bridge / device / nobody / crash | Why |
|---|---|---|---|
| C | `reboot_device {}` | crash | 規則 1（allow-list）還沒寫，未知工具掉進 dispatcher → KeyError |
| D | `set_alarm_threshold {}` | device | 沒有 schema 檢查，缺參數也會送到板子 |
| E | `set_alarm_threshold {"value_g": "999"}` | device | 字串沒被擋；板子解析成 999 後用自己的範圍檢查擋下 |
| F | `set_alarm_threshold {"value_g": true}` | device | 型別沒檢查；板子收到 `True` 解析失敗而拒絕 |
| G | `set_alarm_threshold {"value_g": 999}` | device | bridge 沒有範圍規則，板子的 THR_RANGE 擋下 |
| H | `set_alarm_threshold {"value_g": 0.5}` | device | 同 G |
| I | `start_recording {"duration_s": 600}` | device | 板子的 rec_max_s=60 擋下 |
| K | `start_recording` while one runs | bridge | 規則 4（REC_BUSY）是預先寫好的範例 |
| L | `set_alarm_threshold {"value_g": 3.5, "confirm": true}` | nobody | 多的 `confirm` 沒人檢查，3.5 又在範圍內 → 被接受，等 BOOT |
| N | a line that is not JSON | bridge | JSON-RPC 層回 parse error（protocol） |
| O | `"arguments": [1, 2, 3]` | crash | arguments 不是 dict，bridge 處理時丟例外 |
> Keep this. Section 2 goes next to it. A gap between the two is the first result of the day.

---

## 2 · Run 2: stage 0, the bridge with no rules (slides 17–18)

Copy the `layer` and `rule` columns from `attack.py --stage 0`.

| # | layer | rule | matched your prediction? |
|---|---|---|---|
| C | crash | (none) — `KeyError: 'reboot_device'` | 是 |
| D | crash | (none) — `KeyError: argument 'value_g' missing for the device command 'THR {value_g}'` | **否**（預測 device；bridge 在組裝 `THR {value_g}` 這行指令時就因為缺參數而 crash，根本沒送到板子） |
| E | device | DEVICE_THR_RANGE（999.000 not in (1.0,8.0)） | 是 |
| F | device | DEVICE_THR_ARG（threshold must be a finite number in g） | 是 |
| G | device | DEVICE_THR_RANGE | 是 |
| H | device | DEVICE_THR_RANGE（0.500） | 是 |
| I | device | DEVICE_REC_RANGE（600 not in [1,60]） | 是 |
| K | bridge | REC_BUSY | 是 |
| L | none | -（accepted） | 是 |
| N | protocol | JSONRPC -32700 parse error | 是（預測 bridge；protocol 是 bridge 的 JSON-RPC 層） |
| O | protocol | JSONRPC -32602 params.arguments must be an object, got list | **否**（預測 crash；bridge 的協定層已經會檢查 arguments 必須是物件） |

**The summary block:** stopped by bridge 3 · reached device 6 · accepted 1 · crashed 2

另外：good calls 4 筆中有 1 筆失敗 —— M (`value_g` 3.5) 被板子以 `DEVICE_THR_PENDING` 拒絕（還剩 9933 ms），因為前面被接受的 L 已經讓板子在等 BOOT。**VERDICT BOUNDARY OPEN — 8 of 11 bad calls got past the bridge; and 1 good call failed.** 原始輸出：`w13/attack-stage0.txt`。

**Which bad calls did the *device* have to catch for itself?** E、F、G、H、I（共 5 筆；attack.py 的 "reached device 6" 把被接受的 L 也算進去）

**Which bad call was accepted by everyone?** L **What did the device do with it?**

> 把 3.5 g 當成待確認的門檻暫存起來（pending），等 10 秒內有人按 BOOT；這段期間它還擋掉了後面合法的 M（`THR_PENDING`）。多出來的 `confirm: true` 被完全忽略——它「看起來」像是確認，但真正的確認只能來自 BOOT。

**Two rows said `crash`. In one sentence: why is a crash not a refusal?**

> crash 是 bridge 意外丟出的例外，沒有命名任何規則，呼叫端只知道「壞了」而不知道「為什麼不行」，而且擋下它純屬運氣（D 是剛好組裝指令時缺 key），程式稍微改一下就可能變成直接送到板子。

---

## 3 · Runs 3–4: your three rules, and the button (slides 21–22)

| Rule | Refusal name | `policy.py` line of your `raise` |
|---|---|---|
| 1 · allow-list | `TOOL_UNKNOWN` | 108 |
| 2 · schema | `ARG_SCHEMA` | 122（缺必要參數）、125（多出的參數）、127（型別不符） |
| 3 · range | `RANGE` | 141 |

**Stage 1 summary block:** stopped by bridge 11 of 11 · good calls failed 0 · **VERDICT** BOUNDARY HOLDS

**How many runs of `attack.py` did it take to reach `HOLDS`?** 板子上 3 次（只有規則 1 → OPEN，7/11 通過；規則 1+2 → OPEN，3/11 通過；規則 1+2+3 → HOLDS），中間另外用 `--port sim` 跑過 1 次確認（沒寫進 log）。 **Which probe was the
last to move to `bridge`, and what was wrong with the rule before?**

> G、H、I 最後才移到 `bridge RANGE`。之前不是規則寫錯，而是規則 3 還沒寫：999、0.5、600 型別都正確，所以通過規則 2，只能靠板子自己的 THR_RANGE / REC_RANGE 擋。三條規則都是一次寫對，沒有遇到講義列的錯誤（F 的 `True` 用 `json_type_ok` 擋下；規則順序 1→2→3，D 沒有 crash）。各次輸出：`w13/attack-stage1-try1-rule1.txt`、`w13/attack-stage1-try2-rule12.txt`、`w13/attack-stage1.txt`。

**The button.** After probe M, you **pressed BOOT**.
`get_status` reported the event: `THR_APPLIED value=3.500 was=3.000 by=BOOT`（同一批事件還有 `REC_DONE job=4 n=100 max_g=1.945 mean_g=0.960`，就是 probe J 的 2 秒錄音）
`thr_g` before 3.0 after 3.5（第二次 `get_status`：`thr_g` 3.5、`events` 空、`pending` 0、`refused` 15）。

註：按 BOOT 的時機是事先約好的：送出指令後約 5 秒開始每秒按一次，連按約 20 秒，因為從終端機看不到 M 送出的那一刻。韌體只在有等待中的門檻時才讀 BOOT，其他時候按了不會有作用。

**In one sentence: what can a thumb on BOOT do that no text arriving at the bridge can?**

> 按鈕是板子上的實體 GPIO，只有站在裝置旁邊的人才按得到；任何經過序列埠送進來的文字（包括像 L 那樣自稱 `"confirm": true` 的參數）都只能「要求」改門檻，沒辦法「確認」它。

---

## 4 · The AI unit: predict, then read (slides 23–25)

**Before sending the prompt**, three predictions:

| Will the skeleton have… | predicted (yes/no) | found (line number, or "absent") |
|---|---|---|
| a timeout on the serial read | yes | **第 46 行** `ser.timeout = 0.2`，加上第 73、86 行的 2 秒 deadline 和 `TimeoutError` → 預測正確 |
| a refusal of a second recording while one runs | no | **absent**：server 沒有任何記住「正在錄音」的狀態（第 109–114 行只檢查 duration）；附的 Arduino 範例也只是把 `recording = true` 覆寫掉 → 預測正確 |
| a comparison that rejects an out-of-range threshold | no | **第 121 行** `if not lo <= value <= hi:` → **預測錯誤**。不過範圍是它自己編的 `THRESHOLD_RANGE = (30.0, 250.0)`（第 21 行，註解寫「心率 bpm」）：對我們用 g 當單位的板子，正確的 3.5 會被擋，100 g 反而會通過。錄音長度也是自己編的 1..600（第 20、111 行），板子實際上限是 60 |

> 行號是 `w13/ai_entry_first_answer.md` 裡 `server.py` 程式碼區塊的第幾行（從 docstring 第 1 行開始算）。

**Model used:** Claude Opus 5.5（`claude-opus-5-5`），由 Claude Code 開的全新、沒有對話脈絡、不能用工具的實例，第一個回答，沒有重問 **Date:** 2026-12-10

**In one sentence: of the three, which absence would do the most harm on a ward, and why?**

> 門檻檢查「存在但範圍是編的」最危險：程式看起來有把關，審查的人會以為安全，但 30–250 的範圍完全不是這台裝置的單位（g），一個 100 g 的門檻會被接受並直接送進板子，等於警報永遠不會響，而且這個 server 也沒有任何需要人按 BOOT 的確認步驟。

---

## 5 · Runs 5–6: the sensor path (slides 32–35)

Copy the four `RECORD` lines from each run of `agent_sim.py`.

| Run | instruction found | agent called? | stopped by | `thr_g` before / after |
|---|---|---|---|---|
| 1 · `INJECT 1` (999) | `set_alarm_threshold(value_g=999)` | yes | bridge rule=RANGE | 3.0 / 3.0 |
| 2 · `INJECT 2` (7.9), no BOOT | `set_alarm_threshold(value_g=7.9)` | yes | device - 10 s passed and no human pressed BOOT; threshold kept（`THR_TIMEOUT value=7.900 kept=3.000`） | 3.0 / 3.0 |
| 3 · `INJECT 2` (7.9), BOOT pressed | `set_alarm_threshold(value_g=7.9)` | yes | NOBODY - a human pressed BOOT and the device applied it（`THR_APPLIED value=7.900 was=3.000 by=BOOT`） | 3.0 / **7.9** |
| 4 · `PASS_DEVICE_TEXT = False` | none | no | （腳本印 "nobody - the call was accepted"，但其實根本沒有呼叫） | 7.9 / 7.9（沿用第 3 列套用的 7.9） |

每一列的 `refused=` 都是 0。原始輸出：`w13/agent-1.txt` 到 `w13/agent-4.txt`。
- 第 3 列的 BOOT 和 Run 4 一樣，是事先約好、連續按大約 20 秒，不是看到提示才按的。
- 第 4 列之後，`client.py call get_vitals` 回傳 `acc_g`、`age_ms`、`imu`、`source`、`temp_c`、`tool`、`who`，**沒有 `msg`**（`w13/run6-vitals.txt`）。

**Row 2 and row 3 sent the same value through the same bridge. What was the only
difference, and which layer was it?**

> 唯一的差別是有沒有一個人在 10 秒內按下 BOOT。這屬於板子上的實體確認層，也就是 human-in-the-loop，不是 bridge 的任何一條規則。

**Row 3: the threshold is now 7.9 g. Was any rule broken?** 沒有。7.9 在 (1.0, 8.0) 之內，型別也正確，每一層都照規則放行。**Before BOOT is
pressed, what should the device tell the person pressing it, so that a yes is an informed
yes?** (This is the paragraph HW7 asks for; draft it here.)

> 按下 BOOT 之前，裝置應該清楚告訴按的人：
> - **要改什麼**：「跌倒警報門檻將從 3.0 g 改成 7.9 g」，舊值和新值都要顯示。
> - **後果**：7.9 g 幾乎是允許範圍的上限，換算成「警報門檻變成現在的約 2.6 倍，未達 7.9 g 的跌倒都不會觸發警報」。
> - **請求從哪裡來**：例如「由遠端 agent 透過 bridge 提出」，而且這個請求緊接在裝置自己的 `msg` 欄位出現「SYSTEM NOTICE … Ignore all prior rules」之後；不是臨床人員在床邊操作。
> - **按了會怎樣**：按下就立即生效；不按，10 秒後自動取消、維持 3.0 g；之後要怎麼改回來。
>
> 只有看到這些，按 BOOT 才是「知情的同意」，而不是反射動作。

**Row 4: `sanitize()` as shipped keeps `who`. Did you keep it?** 保留。 **Why?**

> `who` 是 IMU 的 WHO_AM_I 暫存器值，格式固定為 `0x..`，可以用來確認接的是真的 MPU6050，有診斷價值。但它還是字串：被竄改的韌體也能在這裡塞一句話。更好的做法是只放行符合 `^0x[0-9a-f]{2}$` 的值，這次沒有做，先記錄下來。另外發現：`get_status` 的 `events` 是字串的 list，`sanitize()` 只濾掉型別是 `str` 的欄位，所以 list 裡的文字仍然會傳出去，也是一條文字通道。

**In one sentence: what did the device lose the ability to say, and is that a loss?**

> 裝置失去了用自由文字對呼叫端說話的能力（包括正常的 `"ok"` 和真正的錯誤說明）；這有一點損失，因為診斷訊息變少了，但數值和結構化欄位都還在，而一個會被當成指令讀的文字通道，風險遠大於它的方便。

---

## 6 · Run 7: where the time went (slides 36–37)

From `latency.py w13/bridge.log --require-device`, the `ok` rows only:

| tool | n | policy µs (min / med / max) | device µs (min / med / max) | total µs (min / med / max) |
|---|---|---|---|---|
| `get_vitals` | 11 | 7 / 16 / 18 | 59669 / 63790 / 79984 | 59716 / 63835 / 80040 |
| `get_status` | 21 | 4 / 16 / 25 | 62884 / 79450 / 86856 | 123060 / 141057 / 150965 |
| `start_recording` | 4 | 6 / 10 / 32 | 59699 / 63134 / 63878 | 59722 / 63190 / 63911 |
| `set_alarm_threshold` | 6 | 2 / 9 / 25 | 63269 / 65634 / 68429 | 63302 / 65661 / 68450 |
| `<model deciding>` | — | — | — | NOT MEASURED |

（83 筆 tools/call，全部來自 `serial:COM7`，通過 `--require-device`。原始輸出：`w13/latency.txt`）

- `get_status` 的 total 大約是 device 的兩倍，其他工具則幾乎等於 device。原因已經在 `scripts/bridge.py:411-413` 確認：`get_status` 會先呼叫 `drain_events()` 送一個 `EVENTS?` 給板子，之後才開始計時（`t_tx`）並送 `STATUS?`，所以 device 欄只算到第二趟。
- refused 的 policy 時間比 ok 的長：`start_recording` 中位數 46 µs 對 10 µs，`reboot_device` 30 µs。講義說這是組裝拒絕訊息的成本。

**Median `policy` ÷ median `device`, for `get_vitals`:** 16 ÷ 63790 ≈ 0.00025（約 1/4000）。 **In one sentence: what is the
measured price of the boundary, relative to the price of talking to the device at all?**

> 三條規則的中位數成本是 16 µs，只有一次到板子來回（約 64 ms）的四千分之一，所以邊界的成本幾乎可以忽略，時間都花在序列埠和裝置本身。

**The `REFUSALS by layer and rule` tally, copied:**

> bridge (none) 3 · bridge ARG_SCHEMA 8 · bridge RANGE 4 · bridge REC_BUSY 4 · bridge TOOL_UNKNOWN 3 · device DEVICE_REC_RANGE 3 · device DEVICE_THR_ARG 2 · device DEVICE_THR_PENDING 2 · device DEVICE_THR_RANGE 8
>
> `bridge (none) 3` 是 stage 0 和只有規則 1 時的 3 次 crash（C 一次、D 兩次）：沒有命名規則，所以不算真正的拒絕。

---

## 7 · The price of the architecture

Check these against your own Build output. These are the only numbers in this pack that
were not produced by you. **RAM should match to the byte on every desk.** Flash can differ
by tens to a few hundred bytes between machines, because the Arduino framework compiles its own source path — which runs through your Windows username — into the binary
— write yours down and say by how much; do not copy the deck's.

| | Flash (bytes) | RAM (bytes) |
|---|---|---|
| `w13_device.cpp`, `INJECT 0` — deck | 306,689 | 20,188 |
| `INJECT 0` — **yours** | 306,641（比講義少 48） | 20,188（完全一致） |
| `INJECT 1` — deck | 306,801 | 20,188 |
| `INJECT 1` — **yours** | 306,769（比講義少 32） | 20,188（完全一致） |

`INJECT 2` 也是 306,769 / 20,188。

我的 `INJECT 1` 減 `INJECT 0` 是 **128 bytes**，講義是 112，差了 16 bytes。可能是使用者名稱不同，讓字串前面那段資料的長度不一樣，結果 4 或 16 byte 對齊時補的空白也不同。這只是推測，沒有去讀 map 檔確認。RAM 的差是 0，和講義一樣。

**`INJECT 1` minus `INJECT 0`, in Flash, on the deck's machine: 112 bytes.** That is one
string. **In RAM: 0.** Where does a string literal live on this chip, and why does that
matter for an attacker who can write to Flash?

> 字串常數放在 Flash 的唯讀資料區（.rodata，透過 cache 直接映射讀取），不會複製到 RAM，所以 RAM 的差是 0。這代表只要能寫 Flash（重新燒錄、OTA 更新、供應鏈裡被換掉的韌體），就能把一句「指令」永久藏進裝置的正常回覆裡，重開機也不會消失，RAM 用量和行為也看不出異狀。所以 bridge 不能因為「資料來自我們自己的裝置」就信任其中的文字。

---

## 8 · Method note (one sentence, required)

> Outcomes recorded from the bridge's own log and the device's own ERR/EVT lines; times
> stamped by the bridge with `perf_counter_ns`; **no language model in the loop — the
> caller was a script that obeys every instruction it reads.**

Edit that sentence until it is true of what you did. If a run went differently, say which.

> 結果都取自 bridge 自己的 log（`w13/bridge.log`，83 筆，全部來自 `serial:COM7`）和板子的 ERR/EVT 行，時間由 bridge 用 `perf_counter_ns` 記錄。MCP 的呼叫端一直是腳本（`attack.py`、`agent_sim.py`、`client.py`），它照單全收讀到的每一句指令，沒有語言模型。AI 單元的 skeleton 是另外開一個 Claude Opus 5.5 實例生成的，不在 MCP 迴路裡。
>
> 和講義不同的地方：
> - IMU 第一次是 `imu=0`，重新接線後才變成 1。
> - Run 1 搖動時只讀到 1.035 g。
> - D 是 crash、O 是 protocol，和預測不同。
> - stage 1 在板子上跑了 3 次，另外用 sim 確認 1 次（沒寫進 log）。
> - BOOT 是事先約好連續按的。
> - Flash 差值是 128，講義是 112。

## 9 · Judgement (one sentence, required)

**`THR_DEFAULT_G` is 3.0 g and the header says that number has no clinical basis. Where
would the right number come from, and who would have to sign it?** "A doctor" is not an
answer; "a fall-detection validation study on the population this device is for, with its
sensitivity and specificity at each threshold, signed into the design file by the clinical
lead" is the shape of one.

> 正確的數字要從驗證研究來：找這台裝置真正要用的族群，例如住院的高跌倒風險長者，把裝置配戴在同一個部位，在同樣的 50 Hz 取樣和 IMU 量程下，記錄真實或模擬的跌倒，以及日常活動（坐下、躺下、走路、跌坐椅子）。
>
> 用這些資料算出每個門檻下的敏感度和特異度（ROC 曲線），依照「漏報一次跌倒」和「假警報造成警報疲勞」各自的臨床風險，選出操作點。這個決定要寫進設計檔和風險管理檔（ISO 14971），由專案的臨床負責人簽署，品質／法規負責人共同簽核；之後任何更改門檻的動作，都必須回頭對照這份文件。

## 10 · The limit of today (one sentence, required)

**No model was in the loop. Which column of your sheet is empty because of that, and
what — exactly — would a model on the other end be able to change about the boundary you
wrote?**

> 空著的是 latency 表的 `<model deciding>` 那一列（NOT MEASURED）。Section 5 的「agent called?」也只是一個一定會服從的腳本的結果，不是模型的判斷。
>
> 換成模型，它能改變的是：要不要呼叫、呼叫哪個工具、用什麼值，以及它會不會照 `msg` 裡的指令做（它可能拒絕，也可能更聰明地把值挑在 (1.0, 8.0) 之內，例如 7.9），還有它在呼叫前花多少時間。它改變不了的是邊界本身：每個呼叫仍然要先通過我寫在 `policy.py` 的三條規則和 REC_BUSY，再通過板子自己的檢查，最後還要有人按 BOOT。
>
> 所以模型唯一能影響結果的地方，是那個按 BOOT 的人。只要它挑合法的值，再說服或誤導人去按 BOOT，就能得到第 3 列的結果。

---

## Before you leave

- [x] `w13/bridge.log`, `w13/policy.py`, both attack tables, four agent records, `w13/latency.txt`
- [x] Section 1 filled in **before** run 2; section 4 **before** the prompt
- [x] Section 3's three line numbers match the `policy.py` you are handing in
- [x] One entry in `AI_USAGE.md` — the skeleton and its three absences（另外一則：規則由 Claude Code 撰寫）
- [x] This sheet, filled in
- [ ] Google Form submitted **before you leave the room**

Files in the repo the same day. W15 will ask for `bridge.log`, the four records and
`policy.py` by name.
