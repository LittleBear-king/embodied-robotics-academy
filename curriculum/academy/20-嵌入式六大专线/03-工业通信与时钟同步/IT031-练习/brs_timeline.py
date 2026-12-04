"""Exact timing of artificial counts; no frames, packets, devices, or network."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product


@dataclass(frozen=True)
class Timing:
    nominal_ns: object = 2000
    data_ns: object = 500
    nominal_sp: object = Q(3, 4)
    data_sp: object = Q(4, 5)


@dataclass(frozen=True)
class Blocks:
    head: int = 18
    middle: int = 80
    tail: int = 10


def lengths(t):
    raw = (t.nominal_ns, t.data_ns, t.nominal_sp, t.data_sp)
    if any(type(x) not in (int, Q) for x in raw):
        raise ValueError("use exact integers or fractions")
    n, d, a, b = map(Q, raw)
    if not (n > 0 and d > 0 and 0 < a < 1 and 0 < b < 1):
        raise ValueError("invalid classroom timing")
    return n, d, n*a, n*(1-a), d*b, d*(1-b)


def timeline(t=Timing(), b=Blocks(), switched=True):
    if any(type(x) is not int or x < 0 for x in (b.head, b.middle, b.tail)):
        raise ValueError("invalid artificial block counts")
    if type(switched) is not bool:
        raise ValueError("explicit switch control required")
    n, d, nf, na, df, da = lengths(t)
    if not switched:
        d, df, da = n, nf, na
    enter_start = b.head*n
    enter_sample = enter_start + nf
    enter_end = enter_sample + da
    return_start = enter_end + b.middle*d
    return_sample = return_start + df
    return_end = return_sample + na
    total = return_end + b.tail*n
    data_time = return_sample - enter_sample if switched else Q(0)
    return {
        "markers": (enter_start, enter_sample, enter_end, return_start, return_sample,
                    return_end, total),
        "durations": (b.head*n, nf+da, b.middle*d, df+na, b.tail*n),
        "nominal_time_ns": total - data_time,
        "data_time_ns": data_time,
        "total_ns": total,
    }


def rectangle(t, ranges, switched=True):
    if len(ranges) != 3 or any(
        len(pair) != 2 or any(type(x) is not int or x < 0 for x in pair)
        or pair[0] > pair[1] for pair in ranges
    ):
        raise ValueError("bad count interval")
    lower = timeline(t, Blocks(*(p[0] for p in ranges)), switched)["total_ns"]
    upper = timeline(t, Blocks(*(p[1] for p in ranges)), switched)["total_ns"]
    return lower, upper


def rates(t, b, useful, period_ns, switched=True):
    if type(useful) is not int or not 0 <= useful <= b.middle:
        raise ValueError("artificial useful count must fit middle block")
    if type(period_ns) not in (int, Q) or period_ns <= 0:
        raise ValueError("invalid ideal period")
    sample = timeline(t, b, switched)
    total = sample["total_ns"]
    return {
        "busy_fraction": total / Q(period_ns),
        "useful_per_busy_second": useful * 10**9 / total,
        "scheduled_useful_per_second": Q(useful * 10**9, period_ns),
        "logical_per_busy_second": (b.head + b.middle + b.tail + 2) * 10**9 / total,
    }


def verify():
    t, b = Timing(), Blocks()
    row, plain = timeline(t, b), timeline(t, b, False)
    ratio = rates(t, b, 64, 200000)
    changed = replace(t, nominal_sp=Q(2, 3), data_sp=Q(2, 3))
    interval = ((17, 19), (78, 82), (9, 11))
    checks = [
        (row["markers"], (36000, 37500, 37600, 77600, 78000, 78500, 98500)),
        (row["durations"], (36000, 1600, 40000, 900, 20000)),
        (row["nominal_time_ns"], 58000),
        (row["data_time_ns"], 40500),
        (row["nominal_time_ns"] + row["data_time_ns"], row["total_ns"]),
        (row["total_ns"], 98500),
        (plain["total_ns"], 220000),
        (plain["data_time_ns"], 0),
        (plain["markers"], (36000, 37500, 38000, 198000, 199500, 200000, 220000)),
        (plain["total_ns"] / row["total_ns"], Q(440, 197)),
        (ratio["busy_fraction"], Q(197, 400)),
        (ratio["useful_per_busy_second"], Q(128000000, 197)),
        (ratio["scheduled_useful_per_second"], 320000),
        (ratio["logical_per_busy_second"], Q(220000000, 197)),
        (rates(t, b, 64, 400000)["busy_fraction"], Q(197, 800)),
        (rates(t, b, 64, 400000)["useful_per_busy_second"], ratio["useful_per_busy_second"]),
        (rates(t, b, 64, 400000)["scheduled_useful_per_second"], 160000),
        ((b.head+b.middle+b.tail+2)*t.data_ns, 55000),
        (row["markers"][4] - row["markers"][1], (b.middle+1)*t.data_ns),
        (timeline(changed, b)["total_ns"], 98500),
        (timeline(changed, b)["markers"] != row["markers"], True),
        (timeline(t, Blocks(0, 0, 0))["total_ns"], 2500),
        (timeline(t, Blocks(0, 0, 0))["data_time_ns"], 500),
        (timeline(replace(t, data_ns=2000), b)["total_ns"], plain["total_ns"]),
        (rectangle(t, interval), (93500, 103500)),
        (rectangle(t, interval, False), (212000, 228000)),
        (rectangle(t, ((18, 18), (80, 80), (10, 10))), (98500, 98500)),
    ]
    for i, (got, want) in enumerate(checks, 1):
        assert got == want, (i, got, want)
    invalid = [
        lambda: timeline(replace(t, nominal_ns=0)),
        lambda: timeline(replace(t, data_ns=-1)),
        lambda: timeline(replace(t, data_sp=1)),
        lambda: timeline(replace(t, nominal_sp=0)),
        lambda: timeline(replace(t, nominal_sp=.75)),
        lambda: timeline(b=Blocks(-1, 80, 10)),
        lambda: timeline(b=Blocks(18, True, 10)),
        lambda: timeline(switched=1),
        lambda: rectangle(t, ((19, 17), (78, 82), (9, 11))),
        lambda: rates(t, b, 81, 200000),
        lambda: rates(t, b, 64, 0),
    ]
    for case in invalid:
        try:
            case()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid case accepted")
    combinations = 0
    for n, d, a, c, blocks, change in product(
        (Q(1000, 3), Q(5000, 3)), (Q(200, 3), Q(1000, 3)),
        (Q(1, 3), Q(3, 4)), (Q(2, 5), Q(4, 5)),
        (Blocks(0, 0, 0), Blocks(1, 10, 0), Blocks()), (True, False),
    ):
        row = timeline(Timing(n, d, a, c), blocks, change)
        if change:
            want = (blocks.head + blocks.tail + 1)*n + (blocks.middle+1)*d
        else:
            want = (blocks.head + blocks.middle + blocks.tail + 2)*n
        assert sum(row["durations"]) == want == row["total_ns"]
        assert tuple(sorted(row["markers"])) == row["markers"]
        combinations += 1
    print(f"PASS: {len(checks)+len(invalid)} fixed checks and {combinations} exact combinations")


if __name__ == "__main__":
    verify()
    print("markers (ns):", *(str(x) for x in timeline()["markers"]))
    print("nominal time, data time, total (ns):",
          *(str(timeline()[k]) for k in ("nominal_time_ns", "data_time_ns", "total_ns")))
    print("ratio ledger:", rates(Timing(), Blocks(), 64, 200000))
