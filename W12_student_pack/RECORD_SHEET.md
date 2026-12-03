# W12 Record Sheet

> **Correction, 11 Nov 2026 — replaces the 14 Oct note.** **RAM reproduces exactly; Flash does not, and the reason is now measured.** The Arduino framework compiles the full path of its own source files into the binary, and that path runs through your user folder (`C:\Users\<name>\.platformio\…`). So Flash changes with the **length of your Windows username** — not with your project folder, which the 14 Oct note tested correctly but generalised too far from. Measured 11 Nov 2026: the same sketch built through a PlatformIO path 28 characters shorter came out 128 bytes smaller in Flash, with RAM unchanged. **A RAM difference is a signal; a Flash difference of tens of bytes is your username.**

**Name** 陳竑勳  **Student ID** Q36144145  **Date** 2026-12-03（在家完成）

**Bench number** 無（在家）  **Analyser held by** 無：在家沒有邏輯分析儀

Every time and count below is measured by you, in this room, today. **There is no reference
answer on any slide in this deck, and none in this folder.** If a cell is empty at 12:00, say
so — an empty cell is a result, a guessed cell is not.

Every **current** below is one you quoted, with its source written next to it. That is a
different kind of number from a measured one, and this sheet keeps the two in different
columns on purpose.

The only pre-filled numbers anywhere in this pack are the Flash and RAM byte counts in
section 9, because the linker — not the board — produces them, and RAM comes out the same on
every desk in the room.

---

## 1 · Before run A: predict (slide 12)

Do this **before** you build Sketch A. The three clocks are in `sketch_a_clock.cpp`; read them.

| From your own files | Value |
|---|---|
| First clock (MHz) | 240 |
| Third clock (MHz) | 80 |
| `WORK_REPS` | 20000 |

**If the work scaled exactly with the clock, work at the third clock ÷ work at the first =**
**3.0** **×**

**`delay(100)` at the third clock will take** **100** **ms. Why that number?**

> `delay()` 是靠 FreeRTOS tick（由系統計時器驅動）計時，這個計時器的時脈來源不跟 CPU 時脈走，所以「等待 100 ms」不管 CPU 跑 240 還是 80 MHz 都應該是 100 ms；只有「做事」的時間會隨時脈變長。
>
> （第 1 節的預測由 Claude Code 依原理先提出建議，我確認同意後在 Run A 之前寫入；詳見 AI_USAGE.md。）

> Keep this. You compare it against `report.py`'s `DERIVED` lines. If they differ, the
> interesting question is *why*, and answering it is worth more than getting it right.

---

## 2 · Run A: the same work at three clocks (slide 15)

| `cpu_mhz` (what the chip said) | `work_us` (mean of 3) | `work_max_us` | `idle_us` (`delay(100)`) |
|---|---|---|---|
| 240 | 32242 | 32245 | 100265 |
| 160 | 48533 | 48541 | 100397 |
| 80 | 98103 | 98103 | 99684 |

（`w12/runA-clock.txt`，`report.py` → `VERDICT valid`；checksum 484379813。另有 `slowdown 160 vs 240 MHz = 1.505`。）

| From `report.py` | Value |
|---|---|
| `slowdown 80 vs 240 MHz` | 3.043 |
| `clock ratio 240 / 80` | 3.000 |
| `gap, measured - predicted` | +0.043 |
| `idle at 240 / idle at 80` | 1.006 |

**Your section 1 prediction was 3.0×. The measurement was 3.043×. In one sentence, where
did the difference come from?** (Flash cache, memory stalls, interrupts, the timer itself — name
what you think, and say how you would check.)

> 多出的約 1.4 % 我推測來自「每毫秒固定要花一定 CPU 週期」的部分，主要是 FreeRTOS 1 kHz tick 中斷：它每次花的週期數一樣，所以在 80 MHz 下佔用的時間是 240 MHz 時的 3 倍，而且 80 MHz 的 burst 本身也長 3 倍，會被打斷更多次；工作迴圈很小、應該都在 cache 裡，所以我不認為是 Flash cache。**怎麼檢查**：在 burst 前後讀 `ESP.getCycleCount()`，如果三種時脈的 CPU 週期數相同，差距就在 CPU 以外；再用 `portDISABLE_INTERRUPTS()` 包住 burst 重量一次，看 3.043 會不會回到 3.000。兩項我今天都沒有做，**not verified**。

**Did `delay(100)` change with the clock?** **沒有**（100.265 / 100.397 / 99.684 ms，比值 1.006；80 MHz 那次短 0.3 ms，是 1 ms tick 的量化誤差）。**What does that tell you about where a
duty-cycled device spends most of its time?**

> 等待的長度由計時器決定，不由 CPU 時脈決定：降頻只會把「做事」拉長，不會讓「等待」變短。一個 duty-cycled 裝置大部分時間都在等，所以省電的關鍵不是把 CPU 降頻，而是等待的時候要真的進入睡眠（讓電流下降），而不是醒著空轉。

---

## 3 · Energy per burst — a derived number, and which half of it is yours (slide 16)

Energy per burst = **I × V × t**. You measured **t**. You will quote **I** in section 8, and
V is the rail. Fill the time column now; come back for the current column after the budget.

| Clock | `work_us` — **measured** (yours) | I at this clock — **quoted** (source in section 8) | I × t (mA·s) |
|---|---|---|---|
| 240 MHz | **32242 µs**（量的） | 65.9 mA（抄的：Table 5-9，240 MHz 單核 32-bit，Typ2） | 2.125 |
| 80 MHz | **98103 µs**（量的） | 42.6 mA（抄的：Table 5-9，80 MHz 單核 32-bit，Typ2） | 4.179 |

**Ratio of the two I × t values:** **80 MHz ÷ 240 MHz = 1.97**（如果兩個都用 Typ1、周邊時脈全關：28.4 × 0.098103 = 2.786，51.2 × 0.032242 = 1.651，比值 1.69）

**Which of the four numbers in the table did you measure, and which did you copy?** Circle them.

> **量的**：兩個 `work_us`（32242、98103 µs）。**抄的**：兩個電流（65.9、42.6 mA，來自 datasheet）。I × t 是兩者相乘，所以它的可靠程度只和比較弱的那一欄一樣。

**Does the slower clock use less energy per burst, according to this table? Does the table
have the standing to say so?** (The current column was taken under a datasheet condition.
Was that condition your workload?)

> 依這張表，**80 MHz 每次 burst 用的能量反而是 240 MHz 的約 2 倍**，因為電流只降到 65 %，時間卻變成 3 倍：datasheet 裡有一大塊跟時脈無關的固定電流（240 MHz 的 WAITI 仍有 32.9 mA）。但這張表**沒有資格下這個結論**：電流是 datasheet 在「單核跑 32-bit 資料存取指令」條件下量的，不是我的 FIR 迴圈；而且是給 ESP32-S3 和 S3FH8 用的，不是我的 S3R8；量的是晶片，不是整塊板子。我真正量到的只有「慢了 3.04 倍」。

（在加上電流之後才回來填這一節；電流的出處和其他兩列一起寫在第 8 節。）

---

## 4 · Before run 3: predict (slide 27)

Do this **after** run 2 and **before** run 3. Read `SLEEP_MS` and `CYCLES` out of your own
`w12_common.h`, and `awake_us_mean` out of your own run 2.

| From your own files and your run 2 | Value |
|---|---|
| `SLEEP_MS` | 5000 |
| `awake_us_mean`, run 2 | 28046 µs |

**Predicted duty cycle (awake ÷ (awake + sleep)) =** **0.558** **%**（28046 ÷ (28046 + 5000000)）

**Will the measured gap be *exactly* `SLEEP_MS`? If not, longer or shorter, and by roughly
how much?** **不會；會比 5000 ms 長，約 +200 ms（估計範圍 150–250 ms）。** **Why?**

> deep sleep 醒來是重新開機：ROM 開機、bootloader 從 Flash 載入 app、Arduino／ESP-IDF 初始化，全部跑完才到 `setup()` 第一行，而 sketch 在那一行才記下醒來時間，所以整段開機時間都會算進間隔（Run 2 的 light sleep 不重開機，只多 70 µs）。
>
> （第 4 節預測由 Claude Code 依原理建議，我確認同意後在 Run 3 之前寫入。）

---

## 5 · Runs 1–3: the same cycle, three sleep modes (slide 31)

Fill each row in as soon as the report prints. Do not wait until the end.

| # | `sleep_mode_name` | `cycles_done` | `reset_reason_last` | `wake_cause_timer` | `sleep_rejected` | `awake_us_mean` | `sleep_us_mean` | `overhead_us_mean` | **`duty_awake_pct`** |
|---|---|---|---|---|---|---|---|---|---|
| 1 | delay | 5 | POWERON | 5 | 0 | 28046 | 5000089 | 89 | 100.000 |
| 2 | light | 5 | POWERON | 5 | 0 | 28046 | 5000070 | 70 | 0.558 |
| 3 | deep | 5 | DEEPSLEEP | 5 | 0 | 28757 | 5046508 | 46508 | 0.567 |

（Run 3 的 log 有兩個 block：第一個是燒錄後板子自己跑的，第二個是我在監控視窗開著時按 RST 跑的。`w12/run3-b-deep.txt` 只保留第二個，原始 log 存成 `w12/run3-b-deep_raw-two-blocks.txt`。Run 2 第一次的 log 也是同樣情況，只錄到燒錄後自己跑的那次後半段，所以刪掉重錄。每次深睡喚醒時 ROM 都印出 `pro cpu reset by JTAG`，但晶片回報的 `reset_reason` 是 DEEPSLEEP，5 次都是 timer 喚醒。）

**Run 3 only — the second duty cycle `report.py` printed, `duty_awake_incl_boot_pct`:**
**1.483** **%**, and **`overhead share of awake`:** **61.8** **%**

**Section 4 predicted 0.558 %. Run 3 measured 0.567 %（含開機 1.483 %）. Which of the two duty cycles above
is the honest one to put in a power budget, and why?**

> **含開機的 1.483 %。** 那 46.5 ms 的 ROM 開機、bootloader、app 初始化期間，晶片是醒著、CPU 在跑的，只是我的程式還沒開始。用 0.567 % 等於假設這段時間不耗電，會把清醒時間低估 2.6 倍。另外，我預測的間隔是「約 +200 ms」，實測是 +46.5 ms，高估了約 4 倍；但我沒有想到這段開機時間會比 app 本身（28.8 ms）還長，佔清醒時間的 61.8 %。

**Run 1's duty cycle is 100 %. Nothing in the code said "stay awake". What did?**

> 預設值。`delay()` 只是讓 FreeRTOS 把這個 task 掛起，切到 idle task；但沒有開電源管理（沒有 auto light-sleep，也沒有呼叫 `esp_light_sleep_start()`／`esp_deep_sleep_start()`），所以 CPU、時脈和周邊都保持供電。晶片不會自己去睡，只有程式明確要求才會睡；沒有要求，就是 100 % 醒著。

**Run 2 versus run 3: the overhead you paid at every wake, in microseconds, for each.**
Light: **70 µs** Deep: **46,508 µs**（約 660 倍）. **What did deep sleep buy with that overhead, and what did it
cost that this sheet cannot show?**

> 換到的是睡眠期間更低的電流：deep sleep 幾乎只留 RTC 電源域，light sleep 要保留 RAM 和數位核心的電源。代價是每次醒來都要重新開機（46.5 ms 的清醒時間），而且一般 RAM 的內容會全部遺失，只有 `RTC_DATA_ATTR` 變數留得下來。這張表看不到的是**電流**：開機那 46.5 ms 用多少電流、兩種睡眠各用多少電流，我都沒有量。所以 deep sleep 在每 5 秒醒一次的情況下，到底是不是比 light sleep 省電，取決於「省下的睡眠電流 × 5 s」能不能補回「開機電流 × 46.5 ms」，這張表本身回答不了。

---

## 6 · The second clock: the analyser (slide 32)

Run 3, GPIO4, one capture per bench.

| | Value |
|---|---|
| Period, rising edge to rising edge (analyser cursors) | 無：在家，沒有分析儀 |
| HIGH width, rising to falling (analyser cursors) | 無 |
| `period_us` from `report.py` (the board's RTC clock) | 5075265 µs |
| `awake_us_mean` from `report.py` | 28757 µs |
| Period, analyser − board | 無法計算（沒有分析儀） |

**Period − HIGH − `SLEEP_MS` =** 無（沒有分析儀） **ms. That is the boot overhead measured by the
analyser. `report.py`'s `overhead_us_mean` was** **46508** **µs. Do they agree?** 無法比較：沒有外部時鐘，46.5 ms 這個數字只有板子自己的 RTC 慢時鐘作證。

**Both the request and the gap in run 3 were timed on the RTC slow clock. In one sentence:
what can the analyser see about that clock that the board cannot?**

> RTC 慢時鐘本身的頻率誤差：「要求睡 5000 ms」和「量到睡了多久」都是用同一個時鐘數的，如果它快了或慢了幾 %，板子上兩邊會一起偏，永遠看不出來；分析儀用自己的晶振量 GPIO4 的週期，才看得到這個誤差。

*If your bench had no analyser, or the capture failed: say so here, and say what the row
above would have told you.*

> 這週在家完成，沒有邏輯分析儀，所以沒有擷取。如果有的話，表格可以告訴我兩件事：(1) 用外部晶振量到的真實週期和 `period_us` = 5,075,265 µs 差多少，也就是 RTC 慢時鐘的頻率誤差，這會直接放大或縮小 5 秒睡眠和整個 duty cycle；(2) 週期 − HIGH − 5000 ms 這段只看 GPIO4 腳位、不靠板子時鐘量到的開機時間，可以拿來檢查 46,508 µs 這個 overhead。我的預算用的 duty cycle 1.483 % 因此**只經過板子自己的時鐘驗證**。

---

## 7 · Run C: the cost of being reachable (slide 41)

| | Value (µs) |
|---|---|
| `wifi_up_us` | 61794 |
| `scan_us_mean` (from `report.py`) | 5401549（3 次：3388556 / 6608156 / 6207934；spread 3219600） |
| `wifi_down_us` | 3468 |
| `wifi_on_us_total` | 16269908 |
| `ble_up_us` | 218429 |
| `adv_us_actual` | 10000484（要求 10000 ms） |
| `ble_down_us` | 206688 |
| `ble_on_us_total` | 10425601 |

（`w12/runC-radio.txt`，`report.py` → `VERDICT valid`。在家裡測，三次掃描看到 19／16／17 個 Wi-Fi 網路；沒有用手機連 `W12-HR`，所以 BLE 關閉時沒有手機連著。）

**How many bytes of your data did either radio send?** **0**

**The Wi-Fi fixed cost (`up + down`) as a fraction of one scan:** **65,262 ÷ 5,401,549 = 1.21 %**

**If the device woke once a minute to report, the radio window would be on for 5,466,811 µs of
every 60 000 000 µs — a duty of 9.11 %. Compare that with your run 3 duty cycle.**

> 我用「最小的一次 Wi-Fi 活動」來算：up 61,794 + 一次掃描 5,401,549 + down 3,468 = 5,466,811 µs。9.11 % 是 Run 3 含開機 duty（1.483 %）的 **6.1 倍**，也就是光是無線電「開著」的時間，就比 CPU 醒著的時間多好幾倍，而且還沒送出任何資料。如果改用 BLE、只算 up + down（425,117 µs，不廣播），每分鐘的 duty 是 0.71 %，仍然是 Run 3 的一半左右。而無線電開著時的電流比 CPU 醒著時高很多，所以裝置能撐多久，主要是由無線電多久開一次決定。

---

## 8 · The budget (slides 42–45)

### 8.1 The currents, and where each one came from

Copy the three lines of your `currents.txt` here. **A line without a source is not a line.**

| Mode | mA | Source — document, table title, condition |
|---|---|---|
| awake | 65.9 | ESP32-S3 Series Datasheet v2.2, Table 5-9 Current Consumption in Modem-sleep Mode, 240 MHz, single core running 32-bit data access instructions, other core idle, Typ2（周邊時脈全開） |
| sleep | 0.008 | ESP32-S3 Series Datasheet v2.2, Table 5-10 Current Consumption in Low-Power Modes, Deep-sleep, RTC memory and RTC peripherals powered up（8 µA typ）。因為 sketch 用了 `RTC_DATA_ATTR`，也用 GPIO hold |
| radio | 88 | ESP32-S3 Series Datasheet v2.2, Table 5-7 Current Consumption for Wi-Fi (2.4 GHz) in Active Mode, RX 802.11b/g/n HT20。**Peak 欄當平均用**，沒有算主動掃描時的 TX（最高 340 mA） |

共同限制：Table 5-9 和 5-10 寫明只適用 ESP32-S3 和 ESP32-S3FH8，我的板子是 **ESP32-S3R8（有 PSRAM）**，datasheet 說 "might be higher"；三個數字都是**晶片本身**，沒有包括板子上的 CH343 橋接晶片、穩壓器和 LED，所以都是**下限**。所有條件都是 3.3 V、25 °C。

**Your battery:** **500** mAh, from **我自己的選擇：一般 1S 鋰聚合物電池（3.7 V，例如 503035），穿戴式 ESP32 專案常見的大小；不是某個特定型號的規格書**. **Usable fraction:** **0.8**, because
**板子用 3.3 V 穩壓，電池電壓降到約 3.5 V 以下穩壓器就撐不住，剩下的電量用不到；再扣掉老化和溫度。這是我的估計，沒有查電池放電曲線。**

### 8.2 What `budget.py` said

| | without radio | with radio, every **60** s |
|---|---|---|
| `ALWAYS-ON I_avg` (mA) | 65.9000 | 65.9000 |
| `ALWAYS-ON` hours | 6.1 h（0.25 天） | 6.1 h（0.25 天） |
| `DUTY-CYCLED I_avg` (mA) | 0.9852（awake 0.9773 + sleep 0.0079） | 24.8477（awake 0.9773 + sleep 0.0079 + radio 23.8625） |
| `DUTY-CYCLED` hours | **406.0 h（16.92 天）** | **16.1 h（0.67 天）** |
| `RATIO` | 66.9 × | 2.7 × |
| `DOMINANT ROW` | awake：99.2 % | radio：96.0 % |
| hours if sleep were ×10 | 378.8 h（15.78 天） | 16.1 h（0.67 天） |
| hours if sleep were ×100 | 226.6 h（9.44 天） | 15.6 h（0.65 天） |

（兩次輸出都在 `w12/budget.txt`。注意：`budget.py` 每 60 s 算的無線電視窗是 Run C 的整段 `wifi_on_us_total`，也就是 3 次掃描、16.27 s，radio duty 27.1 %，比第 7 節「每分鐘只掃 1 次」的 9.11 % 大 3 倍。）

**Which duty cycle did you feed it — as the app saw it, or including boot? Why?**

> **含開機的那個**：`budget.py` 把 awake 視窗算成 `awake_us_mean + overhead` = 75,265 µs，duty 1.48 %。這是正確的選擇，因為開機的 46.5 ms 晶片是醒著的（理由見第 5 節）。不過我把開機期間也套用 240 MHz 的 awake 電流，這只是近似：ROM 和 bootloader 實際跑的時脈和電流我不知道。

### 8.3 The AI's design through the same arithmetic

From `AI_USAGE.md` entry 1: the model's proposed parts, your sourced currents for them, your
run 3 duty cycle, your capacity.

**Days it would last:** **6.77 天**（它的 200 mAh × 0.8、我的 ESP32-S3 電流列、我的 Run 3 duty、不加無線電）；加上它設計的每小時上傳（用我 Run C 的 Wi-Fi 視窗代替）是 **4.82 天**；睡眠電流 ×100 時是 3.78 天和 3.08 天（`w12/budget_ai_design.txt`）。**It said 7 days. Did it say whether that was achievable?** **有，它說可以**：「7 天約需 50 mAh，200 mAh 理論可撐 10–14 天」。但它每個元件的 µA 都沒有附出處，`budget.py` 也不會接受「AI 說的」當來源。

**In one sentence, what would have to change for the model's design to reach 7 days, and is it
still the device it described?**

> 用我量的 ESP32-S3 時間，每小時上傳一次時，電池要放大到約 290 mAh（1.3829 mA × 168 h ÷ 0.8）才夠 7 天。但這已經不是它描述的裝置了：它要 256 sps 連續取樣、MCU 每 125 ms 醒來一次，而我的 1.48 % 是「每 5 秒醒一次」量出來的。在 ESP32-S3 上每 125 ms deep sleep 一次，光開機就要 46.5 ms，duty 會超過 37 %，平均電流超過 24 mA，200 mAh 只能撐約 6 小時。它的 7 天成立的前提是 nRF52 µA 等級的睡眠電流加上 AFE 的 FIFO，這些數字都沒有出處，我也沒有驗證。

---

## 9 · The price of the architecture

Check these against your own Build output. These are the only numbers in this pack that
were not measured by you. **RAM should match to the byte on every desk.** Flash can differ
by tens to a few hundred bytes between machines, because the Arduino framework compiles its own source path — which runs through your Windows username — into the binary
— write yours down and say by how much; do not copy the deck's.

| | Flash (bytes) | RAM (bytes) |
|---|---|---|
| Sketch A · clock — deck | 266,873 | 18,544 |
| Sketch A — **yours** | 266,841（比 deck 少 32） | 18,544（一致） |
| Sketch B · `SLEEP_MODE 2` — deck | 283,581 | 19,364 |
| Sketch B · `SLEEP_MODE 2` — **yours** | 283,565（比 deck 少 16） | 19,364（一致） |
| Sketch C · radio — deck | 1,275,193 | 63,940 |
| Sketch C — **yours** | 1,275,081（比 deck 少 112） | 63,940（一致） |

**C minus A in Flash, yours: 1,008,240 bytes.** That is two radio stacks. **In RAM: 45,396
bytes.** A device that is "reachable" pays this before it has sent anything, in a resource
you have been budgeting since W11.

**`SLEEP_MODE 0` and `SLEEP_MODE 1` build to different sizes from `SLEEP_MODE 2`.** Build one
of them and write the difference: **`SLEEP_MODE 0` = 267,741 B（−15,824）；`SLEEP_MODE 1` = 283,769 B（+204）** bytes Flash. Where did it go?

> RAM：mode 0 是 18,456，mode 1 是 19,372，mode 2 是 19,364。mode 0 完全沒有呼叫 `esp_sleep_*`、`gpio_hold_*`、`esp_deep_sleep_start()`，linker 就把 ESP-IDF 的睡眠程式（sleep_modes、RTC／電源控制設定、喚醒時的計時補償等）整段丟掉，少了約 15.8 KB。mode 1 換成 `esp_light_sleep_start()`，要多帶「睡前暫停 Flash／cache、醒來還原、補償 esp_timer」的程式，比 deep sleep 多 204 B。這是看程式碼推論的，我沒有用 map 檔逐一核對，**not verified**。

---

## 10 · Method note (one sentence, required)

> Times self-measured on the device by the system timer and the RTC clock; one period
> cross-checked on an external logic analyser; **no current measured — all currents quoted
> from the ESP32-S3 Series Datasheet with table and condition cited.**

Edit that sentence until it is true of what you did. If you had no analyser capture, say so.

> 所有時間都由板子自己量（系統計時器和 RTC 慢時鐘）；**這週在家完成，沒有邏輯分析儀，所以沒有任何時間經過外部時鐘交叉驗證**；**沒有量任何電流**，所有電流都抄自 ESP32-S3 Series Datasheet v2.2（Table 5-7、5-9、5-10），每列都寫了表格和條件；那些表格適用 ESP32-S3／S3FH8 而不是我的 S3R8，而且只算晶片。

## 11 · Judgement (one sentence, required)

**Name the strategy you would not ship for a 7-day wearable, and why — with your own
numbers in the sentence.** "Always-on is worse" is not an answer. "Always-on at my quoted
awake current gives X hours on the capacity I stated; my measured duty cycle gives Y, and the
sleep row I could not measure moves Y by Z if it is 100× off" is.

> 我不會出貨的是「**每 60 秒開一次 Wi-Fi 回報**」的版本：一直醒著時，用抄來的 65.9 mA 和我定的 500 mAh × 0.8，只能撐 6.1 h；只用 deep sleep、照我量到的 1.48 % duty 可以撐 406 h（16.9 天），就算我量不到的睡眠電流錯了 100 倍也還有 227 h（9.4 天），仍然超過 7 天；
>
> 但加上我量到的 16.27 s Wi-Fi 視窗、每 60 s 一次之後，只剩 16.1 h（0.67 天），無線電佔平均電流的 96 %，這時睡眠電流錯 100 倍也只從 16.1 h 變成 15.6 h。決定這個裝置能不能撐 7 天的，是無線電多久開一次，不是睡眠模式。

## 12 · The limit of today (one sentence, required)

**Which column of your budget did no instrument in this room produce, and what instrument —
with what range and what resolution — would have?**

> **電流那一欄**（awake、sleep、radio 三列）沒有任何儀器量過，全部是從 datasheet 抄來的，而且是另一個晶片型號、只算晶片本身。要量的話，需要串在板子 3.3 V 供電上的電源分析儀，例如 Nordic Power Profiler Kit II，量測範圍 200 nA–1 A（自動換檔），解析度依檔位在 100 nA 到 1 mA 之間，取樣率 100 kS/s，平均電流準確度約 ±20 %（Nordic PPK2 產品簡介）。這樣可以用同一台儀器量到 deep sleep 的 µA 級電流、開機那 46.5 ms 的電流，以及 Wi-Fi 掃描的上百 mA 尖峰。

---

## Before you leave

- [x] `runA-clock.txt`, `run1-b-delay.txt`, `run2-b-light.txt`, `run3-b-deep.txt`, `runC-radio.txt` in `w12/`（五個都 `VERDICT valid`）
- [x] `w12/currents.txt` and `w12/budget.txt`（另有 `w12/budget_ai_design.txt`）
- [x] Section 1 filled in **before** run A; section 4 **before** run 3
- [x] The analyser capture and screenshot, or a sentence saying why not（在家，沒有分析儀，見第 6 節）
- [x] `report.py` and `budget.py` committed, so your numbers can be reproduced（作品集 PR #4，已 merge）
- [x] Two entries in `AI_USAGE.md` — the seven-day design and the datasheet row
- [x] This sheet, filled in
- [ ] Google Form submitted **before you leave the room**

Files in the repo the same day. You cannot re-create any of this once the board is
reflashed, and HW6 is due with these numbers in it.
