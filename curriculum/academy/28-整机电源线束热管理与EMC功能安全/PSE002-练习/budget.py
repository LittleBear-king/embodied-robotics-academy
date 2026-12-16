"""Fictional stamped tiles per paper tick; no physical equipment or inputs."""
from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction


@dataclass(frozen=True)
class Segment:
    role: str
    start: int
    stop: int
    rate: int
    unit: str = "tile/tick"
    epoch: str = "paper-e1"


STOP = 6


def validate(rows, roles):
    if set(roles) != {x.role for x in rows}:
        return "MISSING_OR_EXTRA_ROLE"
    for x in rows:
        if x.epoch != "paper-e1":
            return "WRONG_EPOCH"
        if x.unit != "tile/tick":
            return "WRONG_DIMENSION"
        if (not all(type(z) is int for z in (x.start, x.stop, x.rate))
                or not 0 <= x.start < x.stop <= STOP or x.rate < 0):
            return "INVALID_SEGMENT"
    for role in roles:
        cursor = 0
        for x in sorted((x for x in rows if x.role == role), key=lambda x: x.start):
            if x.start < cursor:
                return "OVERLAP_WITHIN_ROLE"
            if x.start > cursor:
                return "UNOBSERVED_GAP"
            cursor = x.stop
        if cursor != STOP:
            return "UNOBSERVED_GAP"
    return None


def direct(rows):
    levels = tuple(sum(x.rate for x in rows if x.start <= t < x.stop)
                   for t in range(STOP))
    return sum(levels), max(levels)


def sweep(rows):
    events = defaultdict(int, {0: 0, STOP: 0})
    for x in rows:
        events[x.start] += x.rate
        events[x.stop] -= x.rate
    level = area = peak = previous = 0
    for t, delta in sorted(events.items()):
        if t > previous:
            area += level * (t-previous)
            peak = max(peak, level)
        level += delta
        previous = t
    if level:
        raise RuntimeError("open event sweep")
    return area, peak


def audit(label, rows, roles, expected):
    reason = validate(rows, roles)
    if reason is not None:
        if reason != expected:
            raise RuntimeError(f"{label}: {reason} != {expected}")
        print(f"{label}: {reason}")
        return
    a, b = direct(rows), sweep(rows)
    area_by_role = defaultdict(int)
    for x in rows:
        area_by_role[x.role] += x.rate * (x.stop - x.start)
    if a != b or a != expected or sum(area_by_role.values()) != a[0]:
        raise RuntimeError(f"{label}: direct={a}, sweep={b}, expected={expected}")
    total, peak = a
    print(f"{label}: tiles={total}, peak_tiles_per_tick={peak}, mean={Fraction(total, STOP)}")


constant = (Segment("motion-note", 0, 6, 3),)
burst = (Segment("motion-note", 0, 2, 9), Segment("motion-note", 2, 6, 0))
multi = burst + (Segment("read-note", 0, 4, 1), Segment("read-note", 4, 6, 0))
audit("same-total-spread", constant, {"motion-note"}, (18, 3))
audit("same-total-concentrated", burst, {"motion-note"}, (18, 9))
audit("two-paper-roles", multi, {"motion-note", "read-note"}, (22, 10))
audit("wrong-unit", (replace(constant[0], unit="tile"),), {"motion-note"}, "WRONG_DIMENSION")
audit("wrong-epoch", (replace(constant[0], epoch="paper-e2"),), {"motion-note"}, "WRONG_EPOCH")
audit("silent-gap-is-not-zero", burst[:1], {"motion-note"}, "UNOBSERVED_GAP")
audit("double-counted-same-role", (burst[0], replace(burst[1], start=1)),
      {"motion-note"}, "OVERLAP_WITHIN_ROLE")
