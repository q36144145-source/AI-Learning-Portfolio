// Sketch A - the same work at three CPU clocks. One question: does a slower
// clock make the work cheaper, or only longer? The board can answer the "longer"
// half by itself. The "cheaper" half needs a current it cannot measure.
#include "w12_common.h"

static const uint32_t MHZ[3] = { 240, 160, 80 };   // APB stays at 80 MHz for all three,
                                                   // so Serial and the timers are unaffected
uint64_t workUs[3], workMaxUs[3], idleUs[3];
uint32_t mhzRead[3], checksum = 0;

void setup() {
  Serial.begin(115200);
  delay(3000);                       // the board re-enumerates after upload
  markPinsInit();

  for (int f = 0; f < 3; f++) {
    setCpuFrequencyMhz(MHZ[f]);
    mhzRead[f] = getCpuFrequencyMhz();   // what the chip SAYS it is running at
    delay(50);

    uint64_t sum = 0, mx = 0;
    for (int rep = 0; rep < 3; rep++) {  // three bursts, mean and max both reported
      MARK_HI(PIN_WORK);
      int64_t t0 = nowUs();
      checksum += runWork();
      uint64_t dt = (uint64_t)(nowUs() - t0);
      MARK_LO(PIN_WORK);
      sum += dt; if (dt > mx) mx = dt;
    }
    workUs[f] = sum / 3; workMaxUs[f] = mx;

    int64_t t1 = nowUs();              // and one thing that is NOT work:
    delay(100);                        // waiting. Does the clock change how long
    idleUs[f] = (uint64_t)(nowUs() - t1);   // 100 ms of nothing takes?
  }
  setCpuFrequencyMhz(240);

  reportBegin("A-clock");
  reportU("cpu_mhz_1",       mhzRead[0]);
  reportU("cpu_mhz_2",       mhzRead[1]);
  reportU("cpu_mhz_3",       mhzRead[2]);
  reportU("work_us_1",       workUs[0]);
  reportU("work_us_2",       workUs[1]);
  reportU("work_us_3",       workUs[2]);
  reportU("work_max_us_1",   workMaxUs[0]);
  reportU("work_max_us_2",   workMaxUs[1]);
  reportU("work_max_us_3",   workMaxUs[2]);
  reportU("idle_us_1",       idleUs[0]);   // delay(100) timed at each clock
  reportU("idle_us_2",       idleUs[1]);
  reportU("idle_us_3",       idleUs[2]);
  reportF("ratio_3_over_1",  workUs[0] ? (double)workUs[2] / (double)workUs[0] : 0.0);
  reportU("checksum",        checksum);   // proves the work was not optimised away
  reportEnd();
}

void loop() { delay(1000); }
