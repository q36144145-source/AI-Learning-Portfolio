# AI_USAGE.md — W12（陳竑勳 Q36144145）

格式同每週：**what I asked · what it answered · how I checked · what I changed**。
實驗在 2026-12-03 上課時於教室完成（文件上的日期 26 Nov 是講義草稿日期）。

---

### 2026-12-03 · "design a wearable ECG recorder that runs 7 days"

**送出前的三個預測**（Run A 之後寫下；由 Claude Code 建議，我同意）
- 回答會出現電流（mA / µA）嗎？ **是**
- 會出現電池容量（mAh）嗎？ **是**
- 會說 7 天是否可達成嗎？ **是**（預期它附粗估並宣稱可以）

**Tool** Claude Opus 5.5（`claude-opus-5-5`），由 Claude Code 開一個**全新、沒有本次對話脈絡**的實例，不准使用工具。第一個回答就是資料，沒有重問。回答原文：`w12/ai_entry1_first_answer.md`。

**What I asked**
> Design a wearable ECG recorder that must run for 7 days continuously. Include the
> hardware selection, the sampling strategy and the communication method.

**What it answered**
題目是英文，但它用繁體中文回答（可能受到 Claude Code 環境語言設定的影響）。
- 元件：MAX30003 ECG AFE + nRF52832（BLE 5）+ 4 Gb SPI NAND + LIS2DH12 加速度計 + **3.7 V LiPo 200 mAh** + TPS62840 buck。
- 取樣：256 sps、存 16-bit、全程連續；AFE 的 FIFO 存滿 32 筆（125 ms）才喚醒 MCU，再做無損壓縮。
- 通訊：BLE 5 store-and-forward，每 1–5 s 送狀態、每小時批次上傳、事件優先上傳。
- 功耗預算：MAX30003 約 60 µA、nRF52 運算約 100 µA、NAND 約 30 µA、BLE 約 40 µA、加速度計約 5 µA、Iq／漏電約 10 µA，「合計約 245 µA，設計值取 300 µA」；「168 h × 0.3 mA ≈ 50 mAh……選 200 mAh 留有充足餘量（理論可撐 10–14 天）」。

四項檢查：
- Did it give ANY current, in mA or uA, for ANY component? **yes**（每個元件都有 µA，加上合計）
- Did it give a battery capacity, in mAh? **yes**（200 mAh）
- Did it say whether 7 days is ACHIEVABLE with what it proposed? **yes**（說可以，還有 2 倍以上餘量）
- If it gave numbers: did it say where they came from? **no**：沒有任何 datasheet、版本、表格或條件，全部是「~」或「約」。唯一有條件的是 MAX30003「256 sps 連續」。

三個預測都猜中了。和講義預期的「只告訴你怎麼做」不同，**它主動做了可行性分析**，但那份分析的每個數字都沒有出處。

**How I checked**
- `budget.py` 只接受寫明 datasheet 或量測儀器的電流，「AI 說的」不算來源，所以它的 nRF52／MAX30003 µA 不能直接放進去。我改成用**它的電池（200 mAh）**、我自己找到出處的 ESP32-S3 電流列（`w12/currents.txt`，ESP32-S3 Series Datasheet v2.2，Table 5-7／5-9／5-10）、我 Run 3 實測含開機的 duty 1.48 %，可用比例 0.8：
  - 不加無線電：**162.4 h = 6.77 天**；睡眠電流 ×100 時是 3.78 天
  - 加上它的每小時上傳（用我 Run C 實測的 16.27 s Wi-Fi 視窗代替，每 3600 s 一次）：**115.7 h = 4.82 天**
  - 輸出在 `w12/budget_ai_design.txt`
- 而且我的 1.48 % 是「每 5 秒醒一次」量出來的。它的設計要每 125 ms 讀一次 FIFO；ESP32-S3 每次 deep sleep 醒來光開機就要 46.5 ms（Run 3），每 125 ms 醒一次的話 duty 會超過 37 %，平均電流超過 24 mA，200 mAh 大約只能撐 6 小時。
- 它的 nRF52832「System-ON 睡眠約 2 µA」、MAX30003「約 85 µW」我**沒有查 Nordic 和 Maxim 的 datasheet，not verified**。

**What I changed**
- 在我量的 ESP32-S3 上要撐 7 天（每小時上傳），電池至少要約 290 mAh（1.3829 mA × 168 h ÷ 0.8）。但如果還要 256 sps 連續取樣，就不能每 125 ms 進一次 deep sleep，只能改用 light sleep（Run 2 的喚醒成本只有 70 µs），而 light sleep 的電流是 240 µA，S3R8 還要再加 PSRAM 的約 140 µA（Table 5-10 註 1）。這樣就不是它描述的那個 300 µA 的裝置了。
- 以後 AI 給設計時，我會要求每個電流都附上 datasheet、表格和條件，再把它放進同一個 `budget.py` 算一次，不接受「理論可撐 10–14 天」這種沒有出處的結論。

---

### 2026-12-03 · asking the model for the ESP32-S3 sleep current

**Tool** 同上：Claude Opus 5.5，全新、沒有脈絡、不准使用工具的實例。回答原文：`w12/ai_entry2_first_answer.md`。

**What I asked**
> What is the deep-sleep current of the ESP32-S3?

**What it answered**
「From the ESP32-S3 datasheet (typical values at 3.3 V and 25 °C, chip only)」：
- Deep-sleep，RTC memory 和 RTC peripherals 開著：about 8 µA
- Deep-sleep，RTC memory 開、RTC peripherals 關：about 7 µA
- Power-off（CHIP_PU 拉低）：about 1 µA
- Light-sleep：about 240 µA

另外主動提醒：開發板（LDO、電源 LED、USB-UART 橋接晶片、PSRAM、外接感測器）的 deep sleep 電流常常是數十 µA 到數 mA；最後說「These values are from memory of the datasheet, not checked against it just now」，並建議去查最新版 datasheet 的 "Current Consumption in Low-Power Modes" 表。

**How I checked**
- 打開 ESP32-S3 Series Datasheet **v2.2**，§5.6.2，**Table 5-10 Current Consumption in Low-Power Modes**：Light-sleep 240、Deep-sleep 中「RTC memory and RTC peripherals are powered up」8、「RTC memory is powered up. RTC peripherals are powered down」7、Power off 1（單位 µA，Typ）。**它的四個數字和條件都和這張表完全一致**，「3.3 V、25 °C、chip only」也正確（§5.6.1 寫的量測條件是 3.3 V、25 °C）。
- 它**沒有說**的：(1) 沒有指出 datasheet 版本和表格編號；(2) §5.6.2 寫明這些數字只適用 ESP32-S3 和 ESP32-S3FH8，**S3R8 這類有 PSRAM 的型號「might be higher」**，它沒有提；(3) Light-sleep 那列的註 1 說有 PSRAM 的晶片要再加 PSRAM 的電流（8 MB 8-line、3.3 V 約 140 µA），它也沒有提。不過它說「開發板會高很多」是對的，也是我預算最大的弱點。
- 它沒有列出 ULP 開著的幾列（170／190／18 µA），我的 sketch 沒用 ULP，所以不影響。

**What I changed**
`currents.txt` 的 sleep 列寫 **0.008 mA**，出處是 **datasheet Table 5-10**，不是 AI：我選「RTC memory and RTC peripherals powered up」那列，因為 sketch 用了 `RTC_DATA_ATTR`（RTC 記憶體）和 GPIO hold（RTC IO）。數字和 AI 給的一樣，但出處是我自己查的表，並且加註了 S3R8 和只算晶片這兩個限制。`budget.py` 的 sensitivity 顯示：不加無線電時，這列錯 100 倍會讓 16.9 天變成 9.4 天。

---

### 2026-12-03 · W12 實驗全程協助（Claude Code，`claude-opus-5-5`）

**What it did**
- 讀完 W12 pack；建立 PlatformIO 專案 `C:\dev\bme3301\w12`；build、燒錄 Sketch A、B（三種 `SLEEP_MODE`）、C，開 serial monitor（因為 `pio.exe` 被 Windows 應用程式控制擋住，改用 `python -m platformio`；monitor 開在另一個 console 視窗）。我負責按 RST。
- 把 log 改名搬到 `w12/`，執行 `report.py` 和 `budget.py`。Run 2 第一次的 log 只錄到燒錄後自己跑的那次，所以刪掉重錄；Run 3 的 log 有兩個 block，只取我按 RST 的那一個，原始 log 另外保留。
- **第 1 節、第 4 節的預測、AI 單元的三個是／否預測，都是它依原理先建議，我同意後採用**（都在對應的 run 之前寫入）。第 4 節預測開機約 +200 ms，實測 +46.5 ms，猜錯了，已照實寫在 Record Sheet。
- 從 ESP32-S3 Series Datasheet v2.2 擷取 §5.6 的表格，**建議 `currents.txt` 三列要選哪一列**；我同意後寫入。電池 500 mAh、0.8、每 60 s 一次無線電，是它建議、我決定採用。
- 起草 Record Sheet 第 2、3、5–12 節的所有文字；開兩個全新的 Claude 實例取得上面兩則的回答，並撰寫本檔案。用網路搜尋核對 PPK2 的規格（第 12 節）。

**How I checked**
- 五個 log 都有完整的 report block，`report.py` 都判定 `VERDICT valid`；Sketch A、B（mode 2）、C 的 RAM 和講義完全一致，Flash 少 16–112 bytes（使用者名稱長度造成的）。
- 預算可以用 `w12/budget.txt` 開頭的兩行指令重現。

**What I changed**
- 預測和電池參數用了 AI 的建議，這點照實揭露在這裡和 Record Sheet。
