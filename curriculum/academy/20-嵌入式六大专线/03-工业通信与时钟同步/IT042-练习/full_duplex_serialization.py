"""Synthetic byte counts and exact times only. No packet, hardware, or network I/O."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product


FWD, REV = "a_to_b", "b_to_a"


def normalized_length(value, scope):
    if type(value) is not int or value < 0:
        raise ValueError("invalid synthetic byte count")
    if scope == "unknown":
        return None
    if scope not in ("mac_with_fcs", "complete_mac_without_fcs"):
        raise ValueError("unsupported classroom length scope")
    length = value + 4 * (scope == "complete_mac_without_fcs")
    if not 64 <= length <= 1518:
        raise ValueError("outside untagged basic-frame fixture")
    return length


def budget(length, rate):
    normalized_length(length, "mac_with_fcs")
    if type(rate) is not int or rate <= 0:
        raise ValueError("positive integral logical bits per second required")
    tbit = Q(10**9, rate)
    mac = 8 * length * tbit
    packet = mac + 64*tbit
    gap = 96*tbit
    return mac, packet, gap, packet+gap


def saturated(length, rate, useful):
    if type(useful) is not int or not 0 <= useful <= length - 18:
        raise ValueError("useful amount outside synthetic data area")
    _, packet, gap, slot = budget(length, rate)
    return Q(10**9) / slot, 8*useful*Q(10**9)/slot


@dataclass(frozen=True)
class Job:
    name: str
    direction: str
    ready: int
    length: int


def timelines(jobs, rate):
    if len({job.name for job in jobs}) != len(jobs):
        raise ValueError("duplicate synthetic name")
    free = {FWD: Q(0), REV: Q(0)}
    last_ready = {FWD: 0, REV: 0}
    series = []
    # Input order is authoritative within a direction; equal times keep input order.
    for work in jobs:
        if (work.direction not in free or type(work.ready) is not int
                or work.ready < last_ready.get(work.direction, 0)):
            raise ValueError("invalid direction or order for this classroom queue")
        _, packet, gap, _ = budget(work.length, rate)
        direction = work.direction
        start = max(Q(work.ready), free[direction])
        end = start + packet
        free[direction] = end + gap
        last_ready[direction] = work.ready
        series.append((work.name, direction, start, end, free[direction]))
    return tuple(series)


def request_response(request, response, rate, forward_flight, return_flight, processing):
    if any(type(x) not in (int, Q) or x < 0 for x in (forward_flight, return_flight, processing)):
        raise ValueError("nonnegative synthetic extras required")
    forward_packet = budget(request, rate)[1]
    reverse_packet = budget(response, rate)[1]
    right_complete = forward_packet + forward_flight
    right_reply_start = right_complete + processing
    left_complete = right_reply_start + reverse_packet + return_flight
    return right_complete, right_reply_start, left_complete


def check():
    fast, slow = 10**9, 10**8
    a = Job("long", FWD, 0, 1518)
    b = Job("reverse", REV, 0, 64)
    c = Job("same_direction", FWD, 0, 64)
    lines = timelines((a, b, c), fast)
    cases = [
        (normalized_length(64, "mac_with_fcs"), 64),
        (normalized_length(60, "complete_mac_without_fcs"), 64),
        (normalized_length(1514, "complete_mac_without_fcs"), 1518),
        (normalized_length(64, "unknown"), None),
        (budget(64, fast), (512, 576, 96, 672)),
        (budget(64, slow), (5120, 5760, 960, 6720)),
        (budget(1518, fast), (12144, 12208, 96, 12304)),
        (budget(1518, slow), (121440, 122080, 960, 123040)),
        (budget(64, 300_000_000)[1], Q(1920)),
        (budget(64, 300_000_000)[0], Q(5120, 3)),
        (saturated(64, fast, 32), (Q(10**9, 672), Q(8*10**9, 21))),
        (saturated(64, fast, 0)[1], 0),
        (lines, (("long", FWD, 0, 12208, 12304),
                 ("reverse", REV, 0, 576, 672),
                 ("same_direction", FWD, 12304, 12880, 12976))),
        (max(x[3] for x in lines[:2]), 12208),
        (timelines((b, a), fast)[1][2], 0),
        (timelines((a, Job("after_idle", FWD, 13000, 64)), fast)[1][2], 13000),
        (timelines((Job("one", FWD, 0, 64), Job("two", FWD, 0, 64)), fast)[-1][3], 1248),
        (request_response(1518, 64, fast, 200, 260, 3000), (12408, 15408, 16244)),
    ]
    for index, (got, wanted) in enumerate(cases, 1):
        assert got == wanted, (index, got, wanted)
    bad = (
        lambda: normalized_length(63, "mac_with_fcs"),
        lambda: normalized_length(1519, "mac_with_fcs"),
        lambda: normalized_length(64, "untagged_unspecified"),
        lambda: normalized_length(True, "mac_with_fcs"),
        lambda: budget(64, 0),
        lambda: saturated(64, fast, 47),
        lambda: timelines((a, a), fast),
        lambda: timelines((Job("x", FWD, 5, 64), Job("y", FWD, 4, 64)), fast),
        lambda: request_response(1518, 64, fast, 200, -1, 3000),
    )
    for test in bad:
        try:
            test()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid classroom quantity accepted")
    trials = 0
    for rate, length, other_length, offset in product(
        (slow, fast, 300_000_000), (64, 128, 1518), (64, 1518), (0, 100, 20000),
    ):
        batch = (Job("local", FWD, 0, length), Job("other", REV, offset, other_length),
                 Job("local_next", FWD, offset, other_length))
        r = timelines(batch, rate)
        assert r[1][2] == offset
        assert r[2][2] == max(offset, r[0][4])
        assert r[2][3]-r[2][2] == Q((other_length+8)*8*10**9, rate)
        trials += 1
    print(f"PASS: {len(cases)+len(bad)} fixed checks and {trials} duplex timing contrasts")
    print("four budget columns (ns): MAC, with prefix, gap, continuous slot")
    for rate, length in product((slow, fast), (64, 1518)):
        print(rate, length, tuple(str(x) for x in budget(length, rate)))
    print("parallel and same-direction jobs:", lines)


if __name__ == "__main__":
    check()
