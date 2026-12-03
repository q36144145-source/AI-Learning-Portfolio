# report.py  -  pull ONE W12 REPORT block out of a serial log, check that it adds up,
#               and REFUSE to hand you a duty cycle, a slowdown or a radio window if it
#               does not.
#
# Usage:  python report.py run3-b-deep.txt
#         python report.py "platformio-device-monitor-*.log"     (must match exactly one file)
#         python report.py some.log --block 2                    (a log with more than one block)
#
# Exit code 0 = the block is valid and every number in it may go on the record sheet.
# Exit code 2 = it is not, and the reason is printed. Nothing is guessed, defaulted or
#               silently filled in: a block that cannot be checked is not a measurement.
#
# What this script will NEVER print: a current, an energy, or a battery life. The board
# cannot measure a current, so no report contains one, so none can come out of here.
# budget.py is where currents enter, and it makes you say where each one came from.
#
# Standard library only. No numpy, no matplotlib, nothing to install.
import sys
import glob
import os

BEGIN = "=== W12 REPORT ==="
END = "=== END ==="

# Every key each sketch prints, in the order it prints them. All of them must be present.
KEYS = {
    "A-clock": ["sketch", "work_reps",
                "cpu_mhz_1", "cpu_mhz_2", "cpu_mhz_3",
                "work_us_1", "work_us_2", "work_us_3",
                "work_max_us_1", "work_max_us_2", "work_max_us_3",
                "idle_us_1", "idle_us_2", "idle_us_3",
                "ratio_3_over_1", "checksum"],
    "B-sleep": ["sketch", "work_reps", "sleep_mode", "sleep_mode_name",
                "cycles_planned", "cycles_done", "reset_reason_last",
                "wake_cause_timer", "wake_cause_other", "sleep_rejected",
                "awake_us_mean", "awake_us_max", "work_us_mean",
                "sleep_us_requested", "sleep_us_mean", "sleep_us_min", "sleep_us_max",
                "overhead_us_mean", "overhead_us_max"],
    "C-radio": ["sketch", "work_reps",
                "wifi_up_us", "scan_us_1", "scan_us_2", "scan_us_3",
                "nets_seen_1", "nets_seen_2", "nets_seen_3",
                "wifi_down_us", "wifi_on_us_total",
                "ble_up_us", "adv_ms_requested", "adv_us_actual", "ble_down_us", "ble_on_us_total"],
}
TEXT_KEYS = {"sketch", "sleep_mode_name", "reset_reason_last"}
FLOAT_KEYS = {"ratio_3_over_1"}

MIN_WORK_US = 1000      # a burst shorter than this is inside the timer's own jitter: not a measurement
IDLE_MS = 100           # Sketch A times delay(100) at each clock
CLOCKS = (240, 160, 80)  # what Sketch A asks for, in order


class Invalid(Exception):
    """Raised with a one-paragraph reason whenever a block must not be used."""


# ----------------------------------------------------------------------------- parsing

def blocks(path):
    """Every REPORT block in the file, in order: a list of (dict, complete) pairs."""
    out, cur = [], None
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith(BEGIN):
                if cur is not None:
                    out.append((cur, False))
                cur = {}
                continue
            if line.startswith(END):
                if cur is not None:
                    out.append((cur, True))
                cur = None
                continue
            if cur is not None and "=" in line:
                k, v = line.split("=", 1)
                cur[k.strip()] = v.strip()
    if cur is not None:
        out.append((cur, False))
    return out


def resolve_path(arg):
    """One file, exactly. A pattern that matches several files is refused, not guessed at."""
    hits = sorted(glob.glob(arg)) if any(c in arg for c in "*?[") else [arg]
    if len(hits) == 1 and not os.path.isfile(hits[0]):
        raise Invalid("file not found: %s -- did you move the log into w12/ and rename it? Check which "
                      "of the two w12 folders you are standing in (the one next to scripts/)." % hits[0])
    if len(hits) == 0:
        raise Invalid("no file matches %r. Did the monitor write a .log in this folder?" % arg)
    if len(hits) > 1:
        raise Invalid("%r matches %d files:\n    %s\n  Name the one you mean. The newest is not "
                      "necessarily the run you want." % (arg, len(hits), "\n    ".join(hits)))
    return hits[0]


def parse(path, block_no=None):
    """The one valid-looking block in `path`, as {key: str}. Raises Invalid with a reason."""
    bl = blocks(path)
    if not bl:
        raise Invalid("no '%s' block in %s. Did the run finish? Sketch B prints its block only "
                      "after the LAST cycle - with CYCLES wakes of SLEEP_MS each, that is a while. "
                      "Keep the monitor open until '%s'." % (BEGIN, path, END))
    if block_no is None:
        if len(bl) > 1:
            raise Invalid("%s holds %d report blocks, and this script will not pick one for you. "
                          "Either take a clean log (one run per file), or say which block you mean: "
                          "--block N, with N from 1 to %d." % (path, len(bl), len(bl)))
        d, complete = bl[0]
    else:
        if not 1 <= block_no <= len(bl):
            raise Invalid("--block %d, but %s holds %d block(s)." % (block_no, path, len(bl)))
        d, complete = bl[block_no - 1]
    if not complete:
        raise Invalid("the report block in %s starts but never reaches '%s'. The monitor closed, "
                      "or the board reset, before the block finished printing. Nothing in a cut "
                      "block can be used - take the run again." % (path, END))
    sk = d.get("sketch")
    if sk not in KEYS:
        raise Invalid("the block in %s names sketch %r, which is not one of %s. The w12_common.h "
                      "in src/ is not the pack's, or the log was edited." % (path, sk, sorted(KEYS)))
    missing = [k for k in KEYS[sk] if k not in d]
    if missing:
        raise Invalid("the block in %s is missing %d key(s): %s. Either the log was edited, or the "
                      "sketch in src/ is not the one from the pack." % (path, len(missing), ", ".join(missing)))
    bad = []
    for k in KEYS[sk]:
        if k in TEXT_KEYS:
            continue
        try:
            float(d[k]) if k in FLOAT_KEYS else int(d[k])
        except ValueError:
            bad.append("%s = %r" % (k, d[k]))
    if bad:
        raise Invalid("the block in %s has values that are not numbers: %s. A line was garbled - "
                      "take the run again." % (path, "; ".join(bad)))
    return d


def numbers(d):
    n = {}
    for k, v in d.items():
        if k in TEXT_KEYS:
            n[k] = v
        elif k in FLOAT_KEYS:
            n[k] = float(v)
        else:
            try:
                n[k] = int(v)
            except ValueError:
                n[k] = v
    return n


# ----------------------------------------------------------------------------- checking

def check_a(n):
    refuse, notes, derived = [], [], []
    mhz = (n["cpu_mhz_1"], n["cpu_mhz_2"], n["cpu_mhz_3"])
    if mhz != CLOCKS:
        refuse.append("the chip reports it ran at %s MHz, but Sketch A asked for %s. A clock that did "
                      "not change compares nothing: the ratio below would be a ratio of the same thing "
                      "to itself." % (mhz, CLOCKS))
    for i in (1, 2, 3):
        w = n["work_us_%d" % i]
        if w < MIN_WORK_US:
            refuse.append("work_us_%d = %d, under %d us. A burst that short is inside the timer's own "
                          "jitter and interrupt load; raise WORK_REPS in w12_common.h and run again. "
                          "This is not a measurement of the clock." % (i, w, MIN_WORK_US))
        if n["work_max_us_%d" % i] < w:
            refuse.append("work_max_us_%d (%d) is smaller than the mean work_us_%d (%d). The block does "
                          "not agree with itself." % (i, n["work_max_us_%d" % i], i, w))
    if refuse:
        return refuse, notes, derived
    ratio = n["work_us_3"] / n["work_us_1"]
    if abs(ratio - n["ratio_3_over_1"]) > 0.002:
        refuse.append("ratio_3_over_1 = %.3f but work_us_3 / work_us_1 = %.3f." % (n["ratio_3_over_1"], ratio))
        return refuse, notes, derived
    for i in (1, 2, 3):
        idle = n["idle_us_%d" % i]
        if abs(idle - IDLE_MS * 1000) > IDLE_MS * 1000 * 0.05:
            notes.append("idle_us_%d = %d: delay(%d) did not take %d ms at %d MHz. Say so on the sheet; "
                         "the tick clock is supposed to be independent of the CPU clock."
                         % (i, idle, IDLE_MS, IDLE_MS, mhz[i - 1]))
    derived.append("slowdown 80 vs 240 MHz    = %.3f  (work_us_3 / work_us_1)" % ratio)
    derived.append("slowdown 160 vs 240 MHz   = %.3f  (work_us_2 / work_us_1)" % (n["work_us_2"] / n["work_us_1"]))
    derived.append("clock ratio 240 / 80      = %.3f  (your prediction, if the work scaled with the clock)" % (240 / 80))
    derived.append("gap, measured - predicted = %+.3f" % (ratio - 3.0))
    derived.append("idle at 240 / idle at 80  = %.3f  (delay(100) does not get shorter or longer with the clock)"
                   % (n["idle_us_1"] / n["idle_us_3"] if n["idle_us_3"] else 0))
    notes.append("Nothing here says which clock is CHEAPER. That needs a current for each clock, and "
                 "this board cannot measure one. budget.py takes those - with their source.")
    return refuse, notes, derived


def check_b(n):
    refuse, notes, derived = [], [], []
    mode = n["sleep_mode"]
    if n["cycles_done"] < n["cycles_planned"]:
        refuse.append("cycles_done = %d of %d planned. The block was printed early, or the counters were "
                      "reset part-way (a press of RST, a monitor reconnect that toggles DTR, or an upload "
                      "all zero them). Take the run again and leave the board alone until '%s'."
                      % (n["cycles_done"], n["cycles_planned"], END))
        return refuse, notes, derived
    if n["cycles_done"] == 0:
        refuse.append("cycles_done = 0: no cycle completed. Nothing to compute a duty cycle from.")
        return refuse, notes, derived
    if mode == 2 and n["reset_reason_last"] != "DEEPSLEEP":
        refuse.append("sleep_mode is 2 (deep) but the chip says the last boot was %r, not DEEPSLEEP. The "
                      "code asked for deep sleep; the chip did not come back from one. Nothing in this "
                      "block slept. Do not copy a duty cycle out of it." % n["reset_reason_last"])
    if mode == 1 and n["sleep_rejected"] > 0:
        refuse.append("sleep_rejected = %d: the chip DECLINED %d of %d light-sleep requests "
                      "(esp_light_sleep_start did not return ESP_OK). Those cycles stayed awake at full "
                      "current while the code believed it was asleep. Record that as the finding; the "
                      "duty cycle is not valid." % (n["sleep_rejected"], n["sleep_rejected"], n["cycles_done"]))
    if n["wake_cause_timer"] != n["cycles_done"]:
        refuse.append("wake_cause_timer = %d but cycles_done = %d (wake_cause_other = %d). Some wakes were "
                      "not the timer. A sleep that ended for another reason is not the sleep you asked "
                      "for, and its length says nothing about SLEEP_MS." %
                      (n["wake_cause_timer"], n["cycles_done"], n["wake_cause_other"]))
    # Light sleep: ESP-IDF shortens each sleep by its own estimate of the wake-up time and refines that
    # estimate as it goes. The first estimate is too large, so cycle 1 wakes a fixed ~0.2 ms early on every
    # board (TA dry run, 26 Nov: -173 us, identical on every try). Up to 1 ms early is that adjustment,
    # not a broken clock. Deep sleep has no such adjustment and stays strict.
    early_ok = 1000 if mode == 1 else 0
    if mode == 1 and n["sleep_us_requested"] - early_ok <= n["sleep_us_min"] < n["sleep_us_requested"]:
        notes.append("light sleep: one cycle woke %d us early (sleep_us_min = %d). That is ESP-IDF's own "
                     "first-sleep adjustment, not the clock; the block is still valid. The cycle lines show "
                     "which cycle it was." % (n["sleep_us_requested"] - n["sleep_us_min"], n["sleep_us_min"]))
    if n["sleep_us_min"] < n["sleep_us_requested"] - early_ok and mode != 0:
        refuse.append("sleep_us_min = %d, less than the %d us requested. A timer wake cannot arrive early; "
                      "a clock that says it did is not telling the time. Nothing measured with it can be used."
                      % (n["sleep_us_min"], n["sleep_us_requested"]))
    exp_over = n["sleep_us_mean"] - n["sleep_us_requested"]
    if abs(n["overhead_us_mean"] - exp_over) > 2:
        refuse.append("overhead_us_mean = %d but sleep_us_mean - sleep_us_requested = %d. The block does "
                      "not agree with itself." % (n["overhead_us_mean"], exp_over))
    if n["awake_us_max"] < n["awake_us_mean"] or n["sleep_us_max"] < n["sleep_us_mean"]:
        refuse.append("a maximum is smaller than its own mean. The block does not agree with itself.")
    if refuse:
        return refuse, notes, derived

    awake, sleep, over = n["awake_us_mean"], n["sleep_us_mean"], n["overhead_us_mean"]
    period = awake + sleep
    if mode == 0:
        derived.append("duty_awake_pct            = 100.000  (by construction: delay() is awake. This is the baseline)")
        derived.append("period_us                 = %d" % period)
        notes.append("sleep_mode 0 never slept. Its 'sleep' gap is awake time at awake current. The duty "
                     "cycle is 100 % whatever SLEEP_MS says. Use this run as the always-on row, not as a "
                     "duty-cycled one.")
    else:
        duty = 100.0 * awake / period
        derived.append("period_us                 = %d  (awake_us_mean + sleep_us_mean)" % period)
        derived.append("duty_awake_pct            = %.3f  (awake_us_mean / period, as the app saw it)" % duty)
        if mode == 2:
            awake_eff = awake + over
            duty_eff = 100.0 * awake_eff / period
            derived.append("overhead_us_mean          = %d  (the gap was longer than asked: ROM boot + bootloader + app init)" % over)
            derived.append("duty_awake_incl_boot_pct  = %.3f  ((awake + overhead) / period: the chip was AWAKE "
                           "during the overhead, at some current, before your first line ran)" % duty_eff)
            derived.append("overhead share of awake   = %.1f %%  (overhead / (awake + overhead))"
                           % (100.0 * over / awake_eff if awake_eff else 0))
            notes.append("The RTC slow clock measured both the request and the gap, so it cannot see its own "
                         "rate error. The analyser's crystal can. Compare the analyser's period with period_us.")
        else:
            derived.append("overhead_us_mean          = %d  (light sleep: the wake-up cost, no reboot)" % over)
    derived.append("work share of awake       = %.1f %%  (work_us_mean / awake_us_mean)"
                   % (100.0 * n["work_us_mean"] / awake if awake else 0))
    return refuse, notes, derived


def check_c(n):
    refuse, notes, derived = [], [], []
    for i in (1, 2, 3):
        if n["nets_seen_%d" % i] < 0:
            refuse.append("nets_seen_%d = %d: that scan FAILED (negative return code). There is no window "
                          "to time, so scan_us_%d is the time of a failure, not of a scan."
                          % (i, n["nets_seen_%d" % i], i))
    tot = n["wifi_up_us"] + n["scan_us_1"] + n["scan_us_2"] + n["scan_us_3"] + n["wifi_down_us"]
    if abs(tot - n["wifi_on_us_total"]) > 2:
        refuse.append("wifi_on_us_total = %d but up + 3 scans + down = %d. The block does not agree with itself."
                      % (n["wifi_on_us_total"], tot))
    if n["adv_us_actual"] < n["adv_ms_requested"] * 1000:
        refuse.append("adv_us_actual = %d, less than the %d ms requested. The advertising loop ended early."
                      % (n["adv_us_actual"], n["adv_ms_requested"]))
    btot = n["ble_up_us"] + n["adv_us_actual"] + n["ble_down_us"]
    if abs(btot - n["ble_on_us_total"]) > 2:
        refuse.append("ble_on_us_total = %d but up + adv + down = %d." % (n["ble_on_us_total"], btot))
    if refuse:
        return refuse, notes, derived
    scans = [n["scan_us_1"], n["scan_us_2"], n["scan_us_3"]]
    mean = sum(scans) / 3.0
    derived.append("scan_us_mean              = %.0f   spread (max - min) = %d us" % (mean, max(scans) - min(scans)))
    derived.append("wifi fixed cost (up+down) = %d us   per scan = %.0f us"
                   % (n["wifi_up_us"] + n["wifi_down_us"], mean))
    derived.append("ble fixed cost (up+down)  = %d us   advertising = %d us"
                   % (n["ble_up_us"] + n["ble_down_us"], n["adv_us_actual"]))
    notes.append("Both windows are TIME the radio was on. Not one byte of yours was sent. Multiply by a "
                 "current and you have the price of being reachable - and the current is the half you "
                 "have to source, not measure. budget.py.")
    return refuse, notes, derived


def check(d):
    n = numbers(d)
    sk = n["sketch"]
    if sk == "A-clock":
        return check_a(n)
    if sk == "B-sleep":
        return check_b(n)
    return check_c(n)


# ----------------------------------------------------------------------------- main

def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    block_no = None
    if "--block" in argv:
        i = argv.index("--block")
        try:
            block_no = int(argv[i + 1])
            args = [a for a in args if a != argv[i + 1]]
        except (IndexError, ValueError):
            sys.exit("usage: python report.py <logfile> [--block N]")
    if len(args) != 1:
        sys.exit("usage: python report.py <logfile> [--block N]   (exactly one file)")

    try:
        path = resolve_path(args[0])
        d = parse(path, block_no)
    except Invalid as e:
        print("REFUSED  %s" % e)
        return 2

    print("file  ", path)
    for k in KEYS[d["sketch"]]:
        print("%-22s %s" % (k, d[k]))
    print()

    refuse, notes, derived = check(d)
    for m in derived:
        print("DERIVED  " + m)
    for m in notes:
        print("CHECK    " + m)
    for m in refuse:
        print("REFUSED  " + m)
    print()
    if refuse:
        print("VERDICT  NOT VALID. Do not copy any number from this block onto the record sheet.")
        print("         Write down that the run was refused, and why, and take it again.")
        return 2
    print("VERDICT  valid: the block agrees with itself and every number in it is a time or a count")
    print("         the board measured. There is no current in it, because the board has none to give.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
