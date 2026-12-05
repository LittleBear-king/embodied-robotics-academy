"""Closed synthetic paper exercises; integer seconds, invented identifiers."""
from dataclasses import dataclass
from fractions import Fraction

LABELS = "PDH"

def wall(lo, hi, groups):
    if type(lo) is not int or type(hi) is not int or lo >= hi or set(groups) != set(LABELS):
        raise ValueError("invalid wall definition")
    intervals = []
    boundaries = {lo, hi}
    for i, label in enumerate(LABELS):
        for l, r in groups[label]:
            if type(l) is not int or type(r) is not int or r < l:
                raise ValueError("invalid evidence interval")
            l, r = max(lo, l), min(hi, r)
            if l < r:
                boundaries.update((l, r))
                intervals.append((1 << i, l, r))
    durations = [0] * 8
    ticks = sorted(boundaries)
    for l, r in zip(ticks, ticks[1:]):
        mask = 0
        for key, a, b in intervals:
            if a <= l < b:
                mask |= key
        durations[mask] += r - l
    p = sum(durations[i] for i in range(8) if i & 1)
    d = durations[2] + durations[6]
    h = durations[4]
    return tuple(durations), (p, d, h, durations[0])

@dataclass(frozen=True)
class Request:
    name: str
    release: int
    start: int | None
    end: int | None
    outcome: str
    mode: str
    done_id: str | None = None

def percentile(values, num, den):
    if not 0 < num <= den:
        raise ValueError("invalid percentile")
    values = sorted(values)
    return values[(len(values)*num + den - 1)//den - 1] if values else None

def read_requests(lo, hi, rows):
    rows = tuple(rows)
    if lo >= hi or len({r.name for r in rows}) != len(rows):
        raise ValueError("invalid scope or duplicate request")
    completed = set()
    times = []
    normal = assisted = fail = unknown = 0
    for r in rows:
        if not (lo <= r.release < hi) or r.mode not in ("auto", "assist", "unknown"):
            raise ValueError("wrong release or mode")
        if r.start is not None and not (r.release <= r.start < hi):
            raise ValueError("invalid start")
        if r.outcome == "unknown":
            if r.end is not None or r.done_id is not None:
                raise ValueError("unknown with a terminal claim")
            unknown += 1
            continue
        if r.outcome not in ("pass", "fail") or r.start is None or r.end is None or not (r.start < r.end < hi):
            raise ValueError("invalid terminal claim")
        if not r.done_id or r.done_id in completed:
            raise ValueError("missing or duplicate terminal evidence")
        completed.add(r.done_id)
        if r.outcome == "fail":
            fail += 1
        elif r.mode == "auto":
            normal += 1
            times.append(r.end - r.start)
        elif r.mode == "assist":
            assisted += 1
        else:
            raise ValueError("pass with unknown mode is outside this exercise schema")
    total = normal + assisted
    return {"requests": len(rows), "normal": normal, "assisted": assisted,
            "fail": fail, "unknown": unknown,
            "throughput_observed": Fraction(total, hi-lo),
            "p50": percentile(times, 1, 2), "p95": percentile(times, 95, 100),
            "max": max(times, default=None)}

GROUPS = {"P": [(0, 10), (90, 100)],
          "D": [(26, 39), (34, 44), (85, 94)],
          "H": [(35, 48), (59, 64), (88, 91)]}
ROWS = (
    Request("a", 10, 10, 12, "pass", "auto", "one"),
    Request("b", 12, 13, 15, "pass", "auto", "two"),
    Request("c", 16, 16, 19, "pass", "auto", "three"),
    Request("d", 20, 20, 24, "pass", "auto", "four"),
    Request("e", 25, 25, 47, "pass", "assist", "five"),
    Request("f", 49, 50, 53, "fail", "auto", "six"),
    Request("g", 54, 54, 57, "pass", "auto", "seven"),
    Request("h", 58, 58, 64, "pass", "assist", "eight"),
    Request("i", 66, 66, 72, "pass", "auto", "nine"),
    Request("j", 73, 74, None, "unknown", "unknown"),
    Request("k", 86, 95, None, "unknown", "unknown"),
    Request("l", 89, None, None, "unknown", "unknown"),
)

if __name__ == "__main__":
    print(wall(0, 100, GROUPS))
    print(read_requests(0, 100, ROWS))
