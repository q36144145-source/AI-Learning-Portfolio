# budget.py  -  the power budget: measured TIMES from your Sketch B report, multiplied by
#               CURRENTS you supply, each with the place it came from written next to it.
#
# Usage:
#   python budget.py --report w12/run3-b-deep.txt --currents w12/currents.txt \
#                    --capacity-mah 500 --usable 0.85
#   optional:  --radio w12/run4-c-radio.txt --radio-every-s 60
#              (adds one radio window per --radio-every-s seconds, using the "radio" row)
#
# What it prints: the average current for always-on and for your measured duty cycle, the
# battery life each implies, the ratio between them, which row dominates the average, and
# what happens to the answer if the sleep current is 10x or 100x the figure you wrote down.
#
# What it refuses: a current with no source; a "measured" current that does not name the
# instrument (this board cannot measure a current, so "measured on the board" is refused);
# a current of zero or less (a zero current is a missing number, not a measurement, and it
# would also be a division by zero); a report that never slept, when asked for a duty-cycled
# line; a capacity or usable fraction you did not state. There are NO defaults for the
# capacity or the usable fraction: a default is a number I made up, and it would be yours.
#
# Standard library only.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import report as rp   # the same block parser and the same refusals

V_NOTE = "mAh x usable / mA = hours. Voltage cancels because capacity is in mAh, not mWh."


class Invalid(Exception):
    pass


# ----------------------------------------------------------------------------- the currents file

def read_currents(path):
    """{mode: (mA, source)} from a three-column text file. Lines: <mode> <mA> <source...>.
    Blank lines and lines starting with # are ignored. Every row must carry a usable source."""
    rows = {}
    try:
        f = open(path, encoding="utf-8")
    except OSError:
        raise Invalid("cannot open the currents file %r. If you have filled one in, give its path "
                      "(usually --currents w12/currents.txt). If not, copy currents_template.txt into w12/ "
                      "as currents.txt and fill it in." % path)
    with f:
        for ln, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 2)
            if len(parts) < 3:
                raise Invalid("line %d of %s has fewer than three columns: %r. Every row is "
                              "<mode> <mA> <source>, and the source is not optional." % (ln, path, line))
            mode, ma, src = parts[0].lower(), parts[1], parts[2].strip()
            if ma.strip("_") == "" or ma == "___":
                raise Invalid("line %d of %s: the current for %r is still blank. Fill it in from a source "
                              "you can cite; do not type a number that feels about right." % (ln, path, mode))
            try:
                ma = float(ma)
            except ValueError:
                raise Invalid("line %d of %s: %r is not a number of milliamps." % (ln, path, parts[1]))
            if ma <= 0:
                raise Invalid("line %d of %s: %r has %g mA. A current of zero or less is not a measurement "
                              "and not a datasheet value - it is a missing number, and a battery life "
                              "computed from it would be a division by zero dressed up as infinity."
                              % (ln, path, mode, ma))
            check_source(mode, src, ln, path)
            rows[mode] = (ma, src)
    return rows


def check_source(mode, src, ln, path):
    low = src.lower()
    if low.startswith("datasheet:"):
        body = src[len("datasheet:"):].strip()
        fields = [p.strip() for p in body.split(",") if p.strip()]
        if len(fields) < 3 or any(f.strip("_") == "" for f in fields):
            raise Invalid("line %d of %s: the datasheet source for %r is %r. It needs three parts, "
                          "comma-separated: the document (with version), the table, and the test condition "
                          "you are matching (clock, what is powered, RF state). A current without its "
                          "condition is a different number from the one in the table." % (ln, path, mode, src))
        return
    if low.startswith("measured:"):
        inst = src[len("measured:"):].strip()
        if inst.strip("_") == "":
            raise Invalid("line %d of %s: %r says 'measured' but names no instrument. Name it, with its "
                          "range setting." % (ln, path, mode))
        # A named meter is a meter, even when the line says which board it was connected to.
        if any(m in inst.lower() for m in ("ppk", "meter", "joulescope", "currentranger", "ina219", "um34")):
            return
        for word in ("board", "esp32", "esp_timer", "software", "sketch", "code", "report"):
            if word in inst.lower():
                raise Invalid("line %d of %s: %r says it was measured with %r. This board has no way to "
                              "measure a current, and no W12 report contains one. If a meter was used, "
                              "name the meter." % (ln, path, mode, inst))
        return
    raise Invalid("line %d of %s: the source for %r must start with 'datasheet:' or 'measured:'. "
                  "Got %r. 'typical', 'about', 'from memory' and 'the AI said' are not sources."
                  % (ln, path, mode, src))


# ----------------------------------------------------------------------------- the report

def load_report(path, want_sketch, block_no=None):
    try:
        p = rp.resolve_path(path)
        d = rp.parse(p, block_no)
    except rp.Invalid as e:
        raise Invalid("%s: %s" % (path, e))
    refuse, notes, derived = rp.check(d)
    if refuse:
        raise Invalid("%s was REFUSED by report.py:\n    %s\n  Fix the run first; a budget built on a "
                      "refused block inherits everything that is wrong with it." % (path, "\n    ".join(refuse)))
    if d["sketch"] != want_sketch:
        raise Invalid("%s is a %s block; this argument needs %s." % (path, d["sketch"], want_sketch))
    return rp.numbers(d)


# ----------------------------------------------------------------------------- arithmetic

def hours(cap, usable, ma):
    return cap * usable / ma


def main(argv):
    opts = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            if i + 1 >= len(argv):
                sys.exit("usage: --report F --currents F --capacity-mah N --usable F [--radio F --radio-every-s N] [--block N]")
            opts[a[2:]] = argv[i + 1]
            i += 2
        else:
            sys.exit("unexpected argument %r" % a)
    for need in ("report", "currents", "capacity-mah", "usable"):
        if need not in opts:
            print("REFUSED  --%s is required. There is no default: a capacity or a usable fraction I "
                  "picked for you would be my number in your report." % need)
            return 2
    try:
        cap = float(opts["capacity-mah"])
        usable = float(opts["usable"])
        if cap <= 0:
            raise Invalid("--capacity-mah must be positive, got %g." % cap)
        if not 0 < usable <= 1:
            raise Invalid("--usable is the fraction of the capacity you count on (0 < f <= 1), got %g." % usable)
        if ("radio" in opts) != ("radio-every-s" in opts):
            raise Invalid("--radio and --radio-every-s go together: a radio window without a repetition "
                          "period has no duty cycle, and a period without a window has nothing to repeat.")

        cur = read_currents(opts["currents"])
        for mode in ("awake", "sleep"):
            if mode not in cur:
                raise Invalid("the currents file has no %r row. Both 'awake' and 'sleep' are required." % mode)
        if "radio" in opts and "radio" not in cur:
            raise Invalid("--radio was given but the currents file has no 'radio' row.")

        block_no = None
        if "block" in opts:
            try:
                block_no = int(opts["block"])
            except ValueError:
                raise Invalid("--block takes a number, got %r." % opts["block"])
        b = load_report(opts["report"], "B-sleep", block_no)
        if b["sleep_mode"] == 0:
            raise Invalid("%s is a sleep_mode 0 run: the board never slept. Its duty cycle is 100 %% by "
                          "construction, so a duty-cycled battery life from it would be fiction. Use the "
                          "light-sleep or deep-sleep run." % opts["report"])
        awake_us = b["awake_us_mean"] + (b["overhead_us_mean"] if b["sleep_mode"] == 2 else 0)
        sleep_us = b["sleep_us_mean"] - (b["overhead_us_mean"] if b["sleep_mode"] == 2 else 0)
        period_us = awake_us + sleep_us
        if sleep_us <= 0 or period_us <= 0:
            raise Invalid("the report's sleep gap is not positive after moving the boot overhead to the "
                          "awake side (sleep_us_mean %d, overhead %d). This does not describe a sleeping "
                          "device." % (b["sleep_us_mean"], b["overhead_us_mean"]))
        duty = awake_us / period_us

        radio_duty, radio_us = 0.0, 0
        if "radio" in opts:
            every = float(opts["radio-every-s"])
            if every <= 0:
                raise Invalid("--radio-every-s must be positive.")
            c = load_report(opts["radio"], "C-radio")
            radio_us = c["wifi_on_us_total"]     # the whole Wi-Fi window, fixed cost and scan together
            radio_duty = radio_us / (every * 1e6)
            if radio_duty > 1:
                raise Invalid("the Wi-Fi window (%d us) is longer than --radio-every-s (%g s): the radio "
                              "would be on more than all of the time." % (radio_us, every))
    except Invalid as e:
        print("REFUSED  %s" % e)
        return 2

    i_awake, s_awake = cur["awake"]
    i_sleep, s_sleep = cur["sleep"]

    print("INPUTS")
    print("  report        %s  (sleep_mode %d, %s)" % (opts["report"], b["sleep_mode"], b["sleep_mode_name"]))
    print("  awake window  %d us per cycle%s" % (awake_us, "  (awake_us_mean + boot overhead)" if b["sleep_mode"] == 2 else ""))
    print("  sleep window  %d us per cycle%s" % (sleep_us, "  (the requested sleep; overhead moved to awake)" if b["sleep_mode"] == 2 else ""))
    print("  duty (awake)  %.4f  = %.2f %%" % (duty, duty * 100))
    print("  capacity      %g mAh, usable fraction %g  (both yours, both stated by you)" % (cap, usable))
    print("  awake         %g mA   <- %s" % (i_awake, s_awake))
    print("  sleep         %g mA   <- %s" % (i_sleep, s_sleep))
    if radio_us:
        i_radio, s_radio = cur["radio"]
        print("  radio         %g mA   <- %s" % (i_radio, s_radio))
        print("  radio window  %d us every %s s  = duty %.5f" % (radio_us, opts["radio-every-s"], radio_duty))
    print()

    # always-on: awake current all the time. duty-cycled: measured duty.
    i_ao = i_awake
    term_awake = i_awake * duty
    term_sleep = i_sleep * (1 - duty)
    term_radio = (cur["radio"][0] * radio_duty) if radio_us else 0.0
    i_dc = term_awake + term_sleep + term_radio
    h_ao, h_dc = hours(cap, usable, i_ao), hours(cap, usable, i_dc)

    print("ALWAYS-ON      I_avg = %.4f mA   -> %.1f h  = %.2f days" % (i_ao, h_ao, h_ao / 24))
    print("DUTY-CYCLED    I_avg = %.4f mA   -> %.1f h  = %.2f days" % (i_dc, h_dc, h_dc / 24))
    print("               = awake %.4f + sleep %.4f%s mA" % (term_awake, term_sleep,
          (" + radio %.4f" % term_radio) if radio_us else ""))
    print("RATIO          duty-cycled / always-on = %.1f x" % (h_dc / h_ao))
    print("               (%s)" % V_NOTE)
    print()

    dom = max((term_awake, "awake"), (term_sleep, "sleep"), (term_radio, "radio"))[1]
    print("DOMINANT ROW   %s: %.1f %% of the duty-cycled average" %
          (dom, 100.0 * {"awake": term_awake, "sleep": term_sleep, "radio": term_radio}[dom] / i_dc))
    print()
    print("SENSITIVITY    the sleep row is the one no instrument in this room measured.")
    for k in (10, 100):
        i_k = term_awake + i_sleep * k * (1 - duty) + term_radio
        print("               if sleep were %3dx (%g mA): I_avg = %.4f mA -> %.1f h = %.2f days"
              % (k, i_sleep * k, i_k, hours(cap, usable, i_k), hours(cap, usable, i_k) / 24))
    print()
    print("VERDICT        arithmetic complete. Every TIME above was measured by your board; every CURRENT")
    print("               was typed by you from the source written next to it. The battery life is only")
    print("               as good as the weaker of those two columns, and today that is the currents.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
