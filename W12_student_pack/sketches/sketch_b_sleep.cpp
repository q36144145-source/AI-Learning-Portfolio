// Sketch B - wake, work, sleep, repeat. The same cycle under three SLEEP_MODEs:
//   0  stay awake: delay(SLEEP_MS). The chip never sleeps. This is the baseline.
//   1  light sleep: the CPU stops, RAM is kept, execution resumes on the next line.
//   2  deep sleep: almost everything is powered off. Waking is a REBOOT: setup()
//      runs again from the top, and only RTC_DATA_ATTR variables survive.
// Every cycle the board records what it ASKED for and what it GOT, and at the
// end it prints both. It never assumes a sleep happened: it reads the reset
// reason and the wake cause back out of the chip and reports them.
#include "w12_common.h"

// These live in RTC slow memory, so they survive deep sleep. They are reset to
// zero by any boot that is NOT a wake from deep sleep (power-on, RST, upload).
RTC_DATA_ATTR uint32_t cyclesDone = 0;
RTC_DATA_ATTR int64_t  sleepEntryWall = 0;     // wallUs() just before the last sleep
RTC_DATA_ATTR uint64_t sumAwakeUs = 0, maxAwakeUs = 0, sumWorkUs = 0;
RTC_DATA_ATTR uint64_t sumSleepUs = 0, minSleepUs = 0, maxSleepUs = 0;
RTC_DATA_ATTR int64_t  sumOverheadUs = 0, maxOverheadUs = 0;
RTC_DATA_ATTR uint32_t wakeTimer = 0, wakeOther = 0, sleepRejected = 0;
RTC_DATA_ATTR char     lastReset[12] = "NONE";

static const char *modeName() {
  return SLEEP_MODE == 0 ? "delay" : (SLEEP_MODE == 1 ? "light" : "deep");
}

static void zeroCounters() {
  cyclesDone = 0; sumAwakeUs = maxAwakeUs = sumWorkUs = 0;
  sumSleepUs = minSleepUs = maxSleepUs = 0; sumOverheadUs = maxOverheadUs = 0;
  wakeTimer = wakeOther = sleepRejected = 0;
}

// The awake half of a cycle: how long the app was running, and how much of that was the work.
static void accountAwake(uint64_t awakeUs, uint64_t workUs) {
  sumAwakeUs += awakeUs; if (awakeUs > maxAwakeUs) maxAwakeUs = awakeUs;
  sumWorkUs  += workUs;
  Serial.printf("  awake_us=%llu  work_us=%llu  -> %s for %u ms\n",
                (unsigned long long)awakeUs, (unsigned long long)workUs, modeName(), (unsigned)SLEEP_MS);
  Serial.flush();                            // nothing left in the UART buffer when the clock stops
}

// The sleep half: what the board asked for, what it got, and what the chip says woke it.
static void accountSleep(uint64_t sleepUs, int64_t overheadUs, esp_sleep_wakeup_cause_t cause) {
  if (cause == ESP_SLEEP_WAKEUP_TIMER) wakeTimer++; else wakeOther++;
  sumSleepUs += sleepUs;
  if (cyclesDone == 0 || sleepUs < minSleepUs) minSleepUs = sleepUs;
  if (sleepUs > maxSleepUs) maxSleepUs = sleepUs;
  sumOverheadUs += overheadUs; if (overheadUs > maxOverheadUs) maxOverheadUs = overheadUs;
  cyclesDone++;
  Serial.printf("cycle %u  wake=%s  asked_us=%llu  got_us=%llu  overhead_us=%lld\n",
                (unsigned)cyclesDone, wakeName(cause), (unsigned long long)SLEEP_MS * 1000ULL,
                (unsigned long long)sleepUs, (long long)overheadUs);
}

static void printReport() {
  reportBegin("B-sleep");
  reportU("sleep_mode",         SLEEP_MODE);
  reportS("sleep_mode_name",    modeName());
  reportU("cycles_planned",     CYCLES);
  reportU("cycles_done",        cyclesDone);
  reportS("reset_reason_last",  lastReset);
  reportU("wake_cause_timer",   wakeTimer);
  reportU("wake_cause_other",   wakeOther);
  reportU("sleep_rejected",     sleepRejected);
  reportU("awake_us_mean",      cyclesDone ? sumAwakeUs / cyclesDone : 0);
  reportU("awake_us_max",       maxAwakeUs);
  reportU("work_us_mean",       cyclesDone ? sumWorkUs / cyclesDone : 0);
  reportU("sleep_us_requested", (uint64_t)SLEEP_MS * 1000ULL);
  reportU("sleep_us_mean",      cyclesDone ? sumSleepUs / cyclesDone : 0);
  reportU("sleep_us_min",       minSleepUs);
  reportU("sleep_us_max",       maxSleepUs);
  reportI("overhead_us_mean",   cyclesDone ? sumOverheadUs / (int64_t)cyclesDone : 0);
  reportI("overhead_us_max",    maxOverheadUs);
  reportEnd();
}

static void finishIfDone() {
  if (cyclesDone < CYCLES) return;
  printReport();
  MARK_LO(PIN_AWAKE);
  while (true) delay(1000);
}

// ---------------------------------------------------------------- deep sleep path
#if SLEEP_MODE == 2
void setup() {
  int64_t wakeWall = wallUs();               // first line: when did the app start?
  markPinsInit();
  gpio_hold_dis((gpio_num_t)PIN_AWAKE);      // release the LOW that was held through the sleep
  MARK_HI(PIN_AWAKE);
  Serial.begin(115200);

  esp_reset_reason_t reason = esp_reset_reason();
  esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
  strncpy(lastReset, resetName(reason), sizeof(lastReset) - 1);

  if (reason != ESP_RST_DEEPSLEEP) {         // a fresh start: nothing to account for yet
    delay(3000);                             // the board re-enumerates after upload
    zeroCounters();
    Serial.printf("fresh start: reset=%s mode=%s - the first sleep begins after this wake\n",
                  resetName(reason), modeName());
    wakeWall = wallUs();
  } else {
    // The chip says this boot is a wake from deep sleep. The RTC clock kept
    // counting through it, so the gap is wakeWall minus the stored entry time.
    uint64_t sleepUs = (uint64_t)(wakeWall - sleepEntryWall);
    int64_t  overheadUs = (int64_t)sleepUs - (int64_t)SLEEP_MS * 1000LL;   // ROM boot + bootloader + app init
    accountSleep(sleepUs, overheadUs, cause);
    finishIfDone();
  }

  MARK_HI(PIN_WORK);                         // the work this wake exists for
  int64_t w0 = nowUs();
  uint32_t cs = runWork();
  uint64_t workUs = (uint64_t)(nowUs() - w0);
  MARK_LO(PIN_WORK);
  (void)cs;

  accountAwake((uint64_t)(wallUs() - wakeWall), workUs);

  MARK_LO(PIN_AWAKE);
  gpio_hold_en((gpio_num_t)PIN_AWAKE);       // keep the marker LOW while asleep
  gpio_deep_sleep_hold_en();
  esp_sleep_enable_timer_wakeup((uint64_t)SLEEP_MS * 1000ULL);
  sleepEntryWall = wallUs();
  esp_deep_sleep_start();                    // does not return. The next line to run is setup().
}
void loop() {}

// ------------------------------------------------------- stay-awake and light-sleep paths
#else
void setup() {
  Serial.begin(115200);
  delay(3000);
  markPinsInit();
  MARK_HI(PIN_AWAKE);
  zeroCounters();
  strncpy(lastReset, resetName(esp_reset_reason()), sizeof(lastReset) - 1);
  Serial.printf("fresh start: reset=%s mode=%s\n", lastReset, modeName());
}

void loop() {
  int64_t wake0 = nowUs();

  MARK_HI(PIN_WORK);
  int64_t w0 = nowUs();
  uint32_t cs = runWork();
  uint64_t workUs = (uint64_t)(nowUs() - w0);
  MARK_LO(PIN_WORK);
  (void)cs;

  accountAwake((uint64_t)(nowUs() - wake0), workUs);

  int64_t s0 = nowUs();
  esp_sleep_wakeup_cause_t cause;
#if SLEEP_MODE == 1
  MARK_LO(PIN_AWAKE);
  esp_sleep_enable_timer_wakeup((uint64_t)SLEEP_MS * 1000ULL);
  esp_err_t rc = esp_light_sleep_start();    // returns when the chip is awake again
  MARK_HI(PIN_AWAKE);
  if (rc != ESP_OK) sleepRejected++;         // the chip DECLINED to sleep. That is a result, not an error.
  cause = esp_sleep_get_wakeup_cause();
#else
  delay(SLEEP_MS);                           // mode 0: the marker stays HIGH. Nothing slept.
  cause = ESP_SLEEP_WAKEUP_TIMER;            // delay() returns on its own timer; count it as a timer wake
#endif
  uint64_t sleepUs = (uint64_t)(nowUs() - s0);
  int64_t overheadUs = (int64_t)sleepUs - (int64_t)SLEEP_MS * 1000LL;

  accountSleep(sleepUs, overheadUs, cause);
  finishIfDone();
}
#endif
