"""Abstract integer scheduling exercises; no network, hardware, or frame format."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    name: str
    rank: int
    cycle: int
    cost: int
    jitter: int = 0


def arrivals(end, cycle, jitter):
    return (end + jitter) // cycle + 1


def assess(tasks, focal, deadline, *, lower_carry=True, higher_backlog=False,
           same_stream_backlog=False):
    if len({t.name for t in tasks}) != len(tasks) or len({t.rank for t in tasks}) != len(tasks):
        raise ValueError("duplicate task name or rank")
    for t in tasks:
        if (any(type(x) is not int for x in (t.rank, t.cycle, t.cost, t.jitter))
                or t.cycle <= 0 or t.cost <= 0 or not 0 <= t.jitter < t.cycle):
            raise ValueError("bad task")
    target = next((t for t in tasks if t.name == focal), None)
    if target is None or type(deadline) is not int or not 0 < deadline <= target.cycle:
        raise ValueError("bad focal task or ideal-relative deadline")
    higher = [t for t in tasks if t.rank < target.rank]
    lower = [t for t in tasks if t.rank > target.rank]
    block = max((t.cost for t in lower), default=0) if lower_carry else 0
    budget = deadline - target.cost - target.jitter
    if higher_backlog or same_stream_backlog:
        return "outside_entry_contract", block, (), None
    w = block
    history = [w]
    while w <= budget:
        following = block + sum(arrivals(w, t.cycle, t.jitter) * t.cost for t in higher)
        if following == w:
            return "proved_in_contract", block, tuple(history), target.jitter + w + target.cost
        w = following
        history.append(w)
    return "bound_not_proved", block, tuple(history), None


def replay(tasks, focal, effective_releases, *, lower_residual=0):
    """Independent work-conserving replay of finite effective arrivals after time zero."""
    by_name = {t.name: t for t in tasks}
    pending = [(r, by_name[name]) for r, name in effective_releases]
    assert all(r >= 0 for r, _ in pending)
    assert sum(t.name == focal and r == 0 for r, t in pending) == 1
    now = lower_residual
    trace = []
    while pending:
        ready = [(t.rank, index) for index, (r, t) in enumerate(pending) if r <= now]
        if not ready:
            now = min(r for r, _ in pending)
            continue
        _, index = min(ready)
        _, work = pending.pop(index)
        start = now
        now += work.cost
        trace.append((work.name, start, now))
        if work.name == focal:
            return start, now, tuple(trace)
    raise AssertionError("unreachable")


def check():
    h = Task("high", 1, 6, 2)
    m = Task("focus", 2, 20, 3)
    l = Task("low", 3, 30, 4)
    large = Task("large", 4, 40, 5)
    ts = (h, m, l)
    checks = [
        (arrivals(0, 6, 0), 1),
        (arrivals(5, 6, 0), 1),
        (arrivals(6, 6, 0), 2),
        (arrivals(5, 6, 1), 2),
        (assess(ts, "focus", 11), ("proved_in_contract", 4, (4, 6, 8), 11)),
        (assess(ts, "focus", 10), ("bound_not_proved", 4, (4, 6, 8), None)),
        (assess(ts, "focus", 5, lower_carry=False), ("proved_in_contract", 0, (0, 2), 5)),
        (assess(ts, "focus", 2), ("bound_not_proved", 4, (4,), None)),
        (assess(ts, "focus", 12, higher_backlog=True), ("outside_entry_contract", 4, (), None)),
        (assess(ts, "focus", 12, same_stream_backlog=True), ("outside_entry_contract", 4, (), None)),
        (assess((m, l, large), "focus", 8), ("proved_in_contract", 5, (5,), 8)),
        (assess((m,), "focus", 3), ("proved_in_contract", 0, (0,), 3)),
        (assess((h, Task("focus", 2, 20, 3, 2), l), "focus", 13),
         ("proved_in_contract", 4, (4, 6, 8), 13)),
        (assess((h, Task("focus", 2, 20, 3, 2), l), "focus", 11)[0], "bound_not_proved"),
        (assess((h, m, large), "focus", 12), ("proved_in_contract", 5, (5, 7, 9), 12)),
        (assess((Task("high", 1, 6, 2, 1), m, large), "focus", 12),
         ("proved_in_contract", 5, (5, 9), 12)),
        (assess((Task("high", 1, 2, 2), m), "focus", 9)[0], "bound_not_proved"),
        (replay(ts, "focus", [(0, "focus"), (0, "low"), (0, "high")])[:2], (2, 5)),
        (replay(ts, "focus", [(0, "focus"), (1, "high")])[:2], (0, 3)),
        (replay(ts, "focus", [(0, "focus"), (4, "high")], lower_residual=4)[:2], (6, 9)),
        (replay(ts, "focus", [(0, "focus"), (0, "high"), (6, "high")], lower_residual=4)[:2], (8, 11)),
        (replay((Task("high", 1, 6, 2, 1), m, l), "focus",
                [(0, "focus"), (0, "high"), (5, "high")], lower_residual=3)[:2], (7, 10)),
        (assess((Task("focus", 1, 20, 3), Task("high", 2, 6, 2), l),
                "focus", 7), ("proved_in_contract", 4, (4,), 7)),
        (assess((Task("focus", 1, 20, 3), Task("high", 2, 6, 2), l),
                "high", 6)[0], "bound_not_proved"),
    ]
    for n, (result, expected) in enumerate(checks, 1):
        assert result == expected, (n, result, expected)
    bad = [
        ((h, h, m), 11), ((h, Task("anon", 2, 10, 1), m), 11),
        ((h, m), 21), ((h, m), 0), ((Task("invalid", 1, 6, 0), m), 11),
        ((Task("invalid", 1, 6, 1, 6), m), 11),
    ]
    for tasks, d in bad:
        try:
            assess(tasks, "focus", d)
        except ValueError:
            pass
        else:
            raise AssertionError((tasks, d))
    from itertools import product
    hj = Task("high", 1, 6, 2, 1)
    second = Task("other", 0, 8, 1, 1)
    tasks = (hj, second, m, l)
    result = assess(tasks, "focus", 20)
    assert result[0] == "proved_in_contract", result
    n = 0
    for p, q, rest, shifts in product(range(6), range(8), range(5), product(range(2), repeat=6)):
        events = [(0, "focus")]
        for t, phase, offset in ((hj, p, 0), (second, q, 3)):
            for index in range(3):
                release = phase + (index - 1) * t.cycle + shifts[offset + index]
                if release >= 0:
                    events.append((release, t.name))
        _, finish, _ = replay(tasks, "focus", events, lower_residual=rest)
        assert finish <= result[3], (events, rest, finish, result)
        n += 1
    print(f"PASS: {len(checks) + len(bad)} fixed checks and {n} synthetic schedules")


if __name__ == "__main__":
    check()
