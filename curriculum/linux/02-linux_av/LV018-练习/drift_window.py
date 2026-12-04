"""Synthetic point and event ledgers only. No clock, media devices, or file input."""

import csv
import io
import sys
from dataclasses import dataclass, replace
from fractions import Fraction as F


@dataclass(frozen=True)
class Point:
    ms: int
    cap_frames: int
    play_frames: int
    used: int
    generation: int = 1
    dropped: int = 0
    padded: int = 0
    flag: str = "ok"


@dataclass(frozen=True)
class Event:
    ms: int
    kind: str


@dataclass(frozen=True)
class Window:
    points: tuple
    capacity: int
    coverage: tuple
    events: tuple = ()
    endpoint_error: int = 2


@dataclass(frozen=True)
class Estimate:
    cap_rate: F
    play_rate: F
    ppm: F
    residual: F
    low: F
    high: F

    def sign(self):
        if self.low > 0:
            return "POSITIVE"
        if self.high < 0:
            return "NEGATIVE"
        return "UNRESOLVED"


class Refusal(ValueError):
    pass


def guard(condition, reason):
    if not condition:
        raise Refusal(reason)


def validate(w):
    p = w.points
    guard(len(p) >= 3, "POINT_COUNT")
    left, right = w.coverage
    guard(left <= p[0].ms and p[-1].ms <= right, "COVERAGE")
    for x in p:
        guard(x.generation == p[0].generation, "GENERATION")
        guard(0 <= x.used <= w.capacity, "BUFFER_BOUND")
        guard(min(x.cap_frames, x.play_frames, x.dropped, x.padded) >= 0, "COUNTER")
        guard(x.flag == "ok", "SNAPSHOT_STATE")
    for a, b in zip(p, p[1:]):
        guard(b.ms > a.ms, "REFERENCE_ORDER")
        dc = b.cap_frames - a.cap_frames
        dp = b.play_frames - a.play_frames
        dd = b.dropped - a.dropped
        dz = b.padded - a.padded
        guard(min(dc, dp, dd, dz) >= 0, "COUNTER")
        guard(b.used - a.used == dc - dd - dp + dz, "BALANCE")
        guard(dd == 0 and dz == 0, "CORRECTION")
    guard(not any(p[0].ms <= e.ms <= p[-1].ms for e in w.events), "EVENT")


def fit(points, field):
    """Ordinary least squares, with intercept, on the same reference axis."""
    xs = [F(p.ms, 1000) for p in points]
    ys = [F(getattr(p, field)) for p in points]
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    centered = [x - mean_x for x in xs]
    slope = sum(x * (y - mean_y) for x, y in zip(centered, ys)) / sum(x * x for x in centered)
    intercept = mean_y - slope * mean_x
    residual = max(abs(y - (intercept + slope * x)) for x, y in zip(xs, ys))
    return slope, residual


def estimate(w):
    validate(w)
    p = w.points
    cap, cres = fit(p, "cap_frames")
    play, pres = fit(p, "play_frames")
    guard(play > 0, "PLAY_RATE")
    guard(w.endpoint_error >= 0, "ERROR_RANGE")
    dc = p[-1].cap_frames - p[0].cap_frames
    dp = p[-1].play_frames - p[0].play_frames
    margin = 2 * w.endpoint_error
    lo_c, hi_c, lo_p, hi_p = dc - margin, dc + margin, dp - margin, dp + margin
    guard(lo_c >= 0 and lo_p > 0, "ERROR_RANGE")
    low = (F(lo_c, hi_p) - 1) * 1000000
    high = (F(hi_c, lo_p) - 1) * 1000000
    return Estimate(cap, play, (cap / play - 1) * 1000000, max(cres, pres), low, high)


def long_window(delta, jitter=(0, 0, 0, 0, 0), capacity=1200):
    points = tuple(Point(i * 5000, 90 + i * (240000 + delta) + j,
                         30 + i * 240000, 1000 + i * delta + j)
                   for i, j in enumerate(jitter))
    return Window(points, capacity, (0, 20000))


def positive_window():
    return long_window(24, (0, 2, -4, 2, 0))


def short_window():
    p = tuple(Point(i * 1000, 90 + 48001 * i, 30 + 48000 * i, 1000 + i) for i in range(3))
    return Window(p, 1200, (0, 2000))


def xrun_window():
    return replace(positive_window(), events=(Event(7500, "capture-overrun"),
                                               Event(13000, "playback-underrun")))


def corrected_window():
    w = positive_window()
    p = tuple(replace(x, dropped=4, padded=4) if i >= 2 else x for i, x in enumerate(w.points))
    return replace(w, points=p)


def change_point(w, i, **changes):
    p = list(w.points)
    p[i] = replace(p[i], **changes)
    return replace(w, points=tuple(p))


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def endpoints_pass(w):
    a, b = w.points[0], w.points[-1]
    return (a.flag == b.flag == "ok" and a.generation == b.generation and b.ms > a.ms
            and b.used - a.used == b.cap_frames - a.cap_frames - (b.play_frames - a.play_frames))


def rejected(w, reason):
    try:
        estimate(w)
    except Refusal as exc:
        check(str(exc) == reason, f"wanted {reason}, received {exc}")
    else:
        raise RuntimeError(f"invalid window accepted: {reason}")


def print_csv(stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("scenario", "record", "ref_ms", "generation", "capacity_frames", "used_frames",
                     "free_frames", "buffer_state", "capture_frames", "playback_frames",
                     "dropped_frames", "padded_frames", "snapshot_flag", "event",
                     "coverage_start_ms", "coverage_end_ms"))
    fixtures = (("positive", positive_window()), ("negative", long_window(-24)),
                ("offset", long_window(0, capacity=1000)), ("short", short_window()),
                ("hidden-xrun", xrun_window()), ("correction", corrected_window()))
    for name, w in fixtures:
        for p in w.points:
            state = "EMPTY" if p.used == 0 else ("FULL" if p.used == w.capacity else "MID")
            writer.writerow((name, "snapshot", p.ms, p.generation, w.capacity, p.used,
                             w.capacity - p.used, state, p.cap_frames, p.play_frames, p.dropped,
                             p.padded, p.flag, "", *w.coverage))
        for e in w.events:
            writer.writerow((name, "event", e.ms, "", "", "", "", "", "", "", "", "", "",
                             e.kind, *w.coverage))


def run(mode):
    w = positive_window()
    if mode == "--positive":
        a = estimate(w)
        check((a.cap_rate, a.play_rate, a.ppm, a.residual) == (F(240024, 5), 48000, 100, 4),
              "exact common-axis fit")
        check(a.sign() == "POSITIVE" and
              (a.low, a.high) == (F(88 * 1000000, 960004), F(104 * 1000000, 959996)),
              "endpoint uncertainty bound")
        check(w.points[0].used == 1000 and w.points[-1].used == 1096, "buffer tendency")
        print("PASS positive: fit=100 ppm; queue 1000->1096; max residual=4 frames")
        return 0
    if mode == "--negative":
        w = long_window(-24)
        a = estimate(w)
        check(a.ppm == -100 and a.sign() == "NEGATIVE" and w.points[-1].used == 904,
              "negative drift drains synthetic queue")
        print("PASS negative: fit=-100 ppm; queue 1000->904")
        return 0
    if mode == "--zero-offset":
        w = long_window(0, capacity=1000)
        a = estimate(w)
        check(a.ppm == 0 and a.residual == 0 and a.sign() == "UNRESOLVED" and not w.events and
              all(x.cap_frames - x.play_frames == 60 and x.used == w.capacity for x in w.points),
              "fixed phase offset and full observed buffer do not mean an Xrun")
        print("PASS offset: fit=0 ppm; a full sample is not an Xrun")
        return 0
    if mode == "--short-window":
        a = estimate(short_window())
        check(a.ppm == F(125, 6) and a.low < 0 < a.high and a.sign() == "UNRESOLVED",
              "short fit nonzero but arithmetic sign not resolved")
        print("PASS short: estimate positive; bounded sign unresolved")
        return 0
    if mode == "--ledger":
        text = io.StringIO()
        print_csv(text)
        text.seek(0)
        rows = list(csv.DictReader(text))
        snaps = [r for r in rows if r["record"] == "snapshot"]
        errors = [r for r in rows if r["record"] == "event"]
        final = [r for r in snaps if r["scenario"] == "positive"][-1]
        check(len(snaps) == 28 and len(errors) == 2 and
              (final["capture_frames"], final["playback_frames"], final["used_frames"],
               final["free_frames"], final["buffer_state"]) == ("960186", "960030", "1096", "104", "MID"),
              "complete synthetic ledgers")
        check([(r["ref_ms"], r["event"], r["used_frames"]) for r in errors] ==
              [("7500", "capture-overrun", ""), ("13000", "playback-underrun", "")],
              "independent errors without invented counts")
        check(any(r["buffer_state"] == "FULL" and r["snapshot_flag"] == "ok" for r in snaps) and
              any(r["dropped_frames"] == r["padded_frames"] == "4" for r in snaps),
              "retain occupancy and correction evidence")
        print("PASS ledger: preserves sample counts, buffer states, and both Xrun events")
        return 0
    if mode == "--csv":
        print_csv(sys.stdout)
        return 0
    cases = {
        "--hidden-xrun": (xrun_window(), "EVENT", 241,
                          "REJECT hidden Xrun: two interior events despite clean endpoints"),
        "--balance": (change_point(w, 2, used=w.points[2].used + 1), "BALANCE", 242,
                      "REJECT adjacent balance: endpoints cancel the interior mismatch"),
        "--uncovered": (replace(w, coverage=(0, 15000)), "COVERAGE", 243,
                        "REJECT missing event coverage: clean snapshot flags are insufficient"),
        "--epoch": (change_point(w, 2, generation=2), "GENERATION", 244,
                    "REJECT mixed generation: identical-looking counters do not join runs"),
        "--correction": (corrected_window(), "CORRECTION", 245,
                         "REJECT corrected interval: four dropped and four padded; queue change still balances"),
        "--capacity": (replace(w, capacity=1000), "BUFFER_BOUND", 246,
                       "REJECT buffer bound: observed used count exceeds declared capacity"),
        "--timestamp": (change_point(w, 2, ms=5000), "REFERENCE_ORDER", 247,
                        "REJECT reference order: two snapshots share one time coordinate"),
    }
    check(mode in cases, "unknown fixed test mode")
    fixture, reason, code, line = cases[mode]
    check(endpoints_pass(fixture), "the simple endpoint check would miss this issue")
    rejected(fixture, reason)
    print(line)
    return code


if __name__ == "__main__":
    check(len(sys.argv) == 2, "choose one fixed test; no data, file, or device argument")
    raise SystemExit(run(sys.argv[1]))
