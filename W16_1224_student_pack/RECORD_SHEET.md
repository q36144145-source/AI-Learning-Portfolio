# Record Sheet — Thursday 24 Dec 2026

Team: team08  Members present: team08 全員 3 人到齊（組員姓名只寫在交 Moodle 的版本）  Board / IMU address: ESP32-S3-DevKitC-1 N16R8（COM7）/ 0x68（who=0x68）

Every value below comes from **your** log or **your** `fault_report.py` output. Nothing is pre-filled.
Upload to Moodle before you leave.

> 記錄方式說明：PlatformIO monitor 在這台筆電上會把按鍵卡住、累積幾下才一起送出（兩次嘗試中，兩下 `f` 都在同一毫秒到達，凍結 0 秒），
> 所以 Part A、B 改用自寫的引導程式（`w16/guided_partA.py`、`guided_partB.py`）佔用 COM7：序列埠收到的每個位元組原樣寫進 log，
> `f` / `g` / `h` / `H` / `c` 和開頭的 reset（RTS，等同按 RST）由程式在指定時間送出；拔、插 SDA 是我照視窗倒數親手做的。
> 檔案：`w16/partA.log`、`partA_report.txt`、`partB.log`、`partB_report.txt`、`partB_hang_timing.log/.txt`。

---

## Part A · Same sensor, two decisions

| From `fault_report.py` | NAIVE | GUARDED |
|---|---|---|
| Lines shown as OK while the data was bad (summary) | **139 of 139** bad lines | **0 of 137** bad lines |
| Unplugged episode: `i2c_err rose by` | 470 | 460 |
| Unplugged episode: first STALE/FAULT (ms after the data went bad) | — | +201 ms（STALE） |
| Unplugged episode: first FAULT (ms) | — | +1001 ms |
| Unplugged episode: OK again (ms after the data came back) | — | +1100 ms |
| Freeze episode: first STALE/FAULT (ms) | — | +560 ms（FAULT +1360 ms，OK again +1100 ms） |
| Episodes in the 20 s untouched (false alarms) | 0 | 0 |

（報告開頭另有一段 621 行的 GUARDED，是程式送 reset 前、板子還停在前一輪 GUARDED 狀態時記到的，沒有壞資料；NAIVE 的凍結 episode 45 行、拔線 episode 94 行全部顯示 OK。）

**A-1.** In the NAIVE run, the firmware counted every failed read (`i2c_err`). Where in the code was
that knowledge thrown away? Give the line.

> `fault_guard.cpp` 第 190 行：`guarded ? stName(st) : "OK",     // NAIVE always says OK`。`i2c_err`（第 188 行印出）和 output task 算出來的 `st`、`why` 都還在，但 NAIVE 在這一行直接寫死 `"OK"`，把「讀取失敗、資料過期」這些已知的事丟掉；第 179 行 `show = !guarded || …` 也讓 NAIVE 照樣印出舊數值。

**A-2.** GUARDED holds FAULT for about a second after the data comes back. Name one thing that would
go wrong if it went back to OK on the first good sample.

> 接觸不良時（SDA 杜邦線鬆動，像我們手環 B1 撞擊時斷電那樣），斷斷續續偶爾讀到一筆好資料，狀態就會在 OK / FAULT 之間快速跳動，而且每次跳回 OK 都把「剛重新喚醒、還沒證明穩定」的那一筆數值當成可信的顯示出來，使用者看到的是忽好忽壞、無法判斷的輸出。

**A-3.** `STALE_MS` is 200. Your device: what is the longest a reading can be old and still be
honest to show? Why that number?

> 約 **20 ms**（2 個取樣週期）。我們手環以 100 Hz（10 ms）取樣，跌倒判斷要看撞擊前 1 s 內的失重；校正數據中最短的失重只有 20 ms（drop-10，`PROGRESS_REPORT.md` §3.3），資料舊於 20 ms 就可能剛好漏掉整段失重，判斷結果就不可信。韌體目前用 tick 跳號（`gaps_seen`）和 `MIN_WINDOW_FRACTION = 0.9`（窗口缺超過 10 % 就不判斷）處理，但沒有把「資料多舊」顯示給使用者。

---

## Part B · When the task stops

| From the log | Value |
|---|---|
| B1: the `BOOT,reason=` word after `h` | **TASK_WDT**（同一次重開，ROM 那行寫的是 `rst:0xc (RTC_SW_CPU_RST)`：panic handler 以軟體重開 CPU，ESP-IDF 回報的原因是 task watchdog） |
| B1: seconds from `EVT … hang once` to the panic text (roughly) | **約 3 s**：用電腦時鐘另外量一次是 3.03 s（`partB_hang_timing.log`；到 BOOT 行 5.32 s）。`partB.log` 裡這段完全沒有 D 行（output task 優先權較低，被卡死的 sensor task 餓死），panic 的時間戳和 `millis()` 對不上，所以不從 log 推算 |
| B2: number of BOOT lines before the first SAFE line | **3**（`crashes=1`、`crashes=2`、`crashes=3`，第 3 行之後立刻 SAFE；SAFE 行共 5 行，送 `c` 後 `BOOT,reason=SW,crashes=0`） |
| B3: did the board reset while SDA was out in GUARDED mode? (yes / no) | **no**（STALE +241 ms → FAULT +1041 ms → OK +1100 ms，`i2c_err` 增加 445，之間沒有 BOOT 行） |

**B-1.** In B3 the sensor gave nothing for 10 s and the watchdog did not fire. Was that a bug in the
watchdog? One sentence.

> 不是：watchdog 只檢查 sensor task 有沒有持續執行到 `esp_task_wdt_reset()`（第 144 行），讀取失敗時 task 照樣在跑、照樣餵狗，「資料壞了」不是「task 停了」，所以這個故障只能靠 output task 的新鮮度檢查抓到。

**B-2.** Where would you have to call `esp_task_wdt_reset()` to make the watchdog **useless**? Give one
place, and say why it hides a hang.

> 放在第 122 行那個無限迴圈裡面（`for (;;) { esp_task_wdt_reset(); }`）：task 已經卡住、不再讀感測器，卻還一直告訴 watchdog「我還活著」，watchdog 永遠不會觸發。同理，放在一個與 sensor task 進度無關、照常在跑的地方（例如 `loop()` 或計時器中斷）餵狗，也會把 sensor task 的卡死藏起來。

**B-3.** Your Demo Day device in a reboot loop: what does the user see, and is that acceptable?

> 我們手環每次開機紅燈會先亮約 2.1 s（`setup()` 的 `delay(2000)`），之後轉綠燈，而且開機後約 4 s 內無法判斷跌倒；陷入重開迴圈時，使用者看到的是紅、綠燈反覆交替，看起來像「有在運作」，其實完全不會偵測跌倒，也不會響。這不可接受：對跌倒偵測來說是無聲的漏報。而且目前韌體沒有註冊 task watchdog、也沒有當機計數，不會像 `fault_guard` 那樣在 3 次後停在 SAFE 並明確顯示故障（例如紅燈 2 Hz）。
