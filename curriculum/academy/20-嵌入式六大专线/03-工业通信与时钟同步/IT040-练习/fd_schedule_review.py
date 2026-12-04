"""Synthetic length/time budgets only; no frame creation, interfaces, or I/O."""
from dataclasses import dataclass, fields, replace
from fractions import Fraction
from itertools import product
from typing import Optional


@dataclass(frozen=True)
class Lengths:
    nominal: int
    data: int
    extra_nominal: int
    extra_data: int
    extra_total: int


@dataclass(frozen=True)
class Stream:
    key: str
    rank: int
    period: int
    release_jitter: int
    deadline: int
    lengths: Lengths


@dataclass(frozen=True)
class Evidence:
    format_scope: Optional[bool] = True
    physical_scope: Optional[bool] = True
    service_scope: Optional[bool] = True
    global_priority_visibility: Optional[bool] = True
    clean_higher_entry: Optional[bool] = True
    clean_same_stream_entry: Optional[bool] = True
    no_unbudgeted_retry: Optional[bool] = True


def budget(length, n=4, d=1):
    values = tuple(getattr(length, x.name) for x in fields(length))
    if (any(type(x) is not int or x < 0 for x in values) or
            any(type(x) is not int or x <= 0 for x in (n, d))):
        raise ValueError("invalid synthetic count or time")
    static = length.nominal*n + length.data*d
    if static <= 0:
        raise ValueError("need positive fixed length")
    remainder = length.extra_total
    added = [0, 0]
    caps = (length.extra_nominal, length.extra_data)
    prices = (n, d)
    for ix in sorted((0, 1), key=lambda j: -prices[j]):
        added[ix] = min(caps[ix], remainder)
        remainder -= added[ix]
    return static, tuple(added), static + sum(c*p for c, p in zip(added, prices))


def validate(streams):
    if len({s.key for s in streams}) != len(streams) or len({s.rank for s in streams}) != len(streams):
        raise ValueError("ambiguous key or priority")
    for s in streams:
        if any(type(x) is not int for x in (s.rank, s.period, s.release_jitter, s.deadline)):
            raise ValueError("integer teaching ticks only")
        if not 0 < s.deadline <= s.period or not 0 <= s.release_jitter < s.period:
            raise ValueError("bad deadline or jitter contract")


def arrivals(w, s):
    return (w + s.release_jitter) // s.period + 1


def review(streams, target, evidence=Evidence()):
    validate(streams)
    object_ = next(s for s in streams if s.key == target)
    names = [f.name for f in fields(evidence)]
    different = tuple(name for name in names if getattr(evidence, name) is False)
    unknown = tuple(name for name in names if getattr(evidence, name) is not True
                    and name not in different)
    if different or unknown:
        return "outside_contract" if different else "unproved_entry", different, unknown

    higher = sorted((s for s in streams if s.rank < object_.rank), key=lambda s: s.rank)
    lower = [s for s in streams if s.rank > object_.rank]
    costs = {s.key: budget(s.lengths)[-1] for s in streams}
    block = max((costs[s.key] for s in lower), default=0)
    own = costs[target]
    waiting_limit = object_.deadline - object_.release_jitter - own
    rows = []
    w = block
    while w <= waiting_limit:
        contributions = tuple((h.key, arrivals(w, h), arrivals(w, h)*costs[h.key])
                              for h in higher)
        candidate = block + sum(c[2] for c in contributions)
        rows.append((w, contributions, candidate))
        if candidate == w:
            return ("proved_single_job", block, waiting_limit, tuple(rows),
                    object_.release_jitter + w + own)
        w = candidate
    return "bound_does_not_prove", block, waiting_limit, tuple(rows), w


def replay(streams, target, initials_residual, effective_releases):
    """An independent finite, deterministic list of fictional ready events."""
    data = {s.key: s for s in streams}
    remaining = list(effective_releases)
    now = initials_residual
    history = []
    assert remaining.count((0, target)) == 1 and all(t >= 0 for t, _ in remaining)
    while remaining:
        ready = [(data[key].rank, i) for i, (t, key) in enumerate(remaining) if t <= now]
        if not ready:
            now = min(t for t, _ in remaining)
            continue
        _, i = min(ready)
        _, key = remaining.pop(i)
        finish = now + budget(data[key].lengths)[-1]
        history.append((key, now, finish))
        if key == target:
            return now, finish, finish + data[key].release_jitter, tuple(history)
        now = finish
    raise AssertionError("target not released")


def fixture():
    return (
        Stream("sync", 1, 210, 20, 210, Lengths(14, 22, 2, 6, 6)),
        Stream("focus", 2, 1000, 15, 500, Lengths(16, 40, 4, 12, 12)),
        Stream("background", 3, 2000, 0, 2000, Lengths(18, 78, 3, 18, 18)),
    )


def check():
    streams = fixture()
    h, m, l = streams
    ladder = review(streams, "focus")
    trace = replay(streams, "focus", 176, [(0, "sync"), (190, "sync"), (0, "focus")])
    cases = [
        (budget(h.lengths), (78, (2, 4), 90)),
        (budget(m.lengths), (104, (4, 8), 128)),
        (budget(l.lengths), (150, (3, 15), 177)),
        (budget(Lengths(4, 5, 2, 3, 4), 1, 4), (24, (1, 3), 37)),
        (budget(Lengths(4, 5, 2, 3, 4), 2, 2), (18, (2, 2), 26)),
        (sum(Fraction(budget(s.lengths)[-1], s.period) for s in streams), Fraction(9031, 14000)),
        (arrivals(189, h), 1), (arrivals(190, h), 2),
        (ladder, ("proved_single_job", 177, 357, (
            (177, (("sync", 1, 90),), 267), (267, (("sync", 2, 180),), 357),
            (357, (("sync", 2, 180),), 357)), 500)),
        (review((h, replace(m, deadline=499), l), "focus")[0], "bound_does_not_prove"),
        (review(streams, "sync"), ("bound_does_not_prove", 177, 100, (), 177)),
        (review(streams, "focus", Evidence(physical_scope=None)),
         ("unproved_entry", (), ("physical_scope",))),
        (review(streams, "focus", Evidence(clean_higher_entry=False, physical_scope=None)),
         ("outside_contract", ("clean_higher_entry",), ("physical_scope",))),
        (review(streams, "focus", Evidence(clean_same_stream_entry=False))[0], "outside_contract"),
        (review(streams, "focus", Evidence(no_unbudgeted_retry=None))[0], "unproved_entry"),
        (review(streams, "focus", Evidence(global_priority_visibility=False))[0], "outside_contract"),
        (review(tuple(reversed(streams)), "focus"), ladder),
        (trace, (356, 484, 499, (("sync", 176, 266), ("sync", 266, 356),
                                  ("focus", 356, 484)))),
        (trace[2] > 498, True),
        (trace[2] <= 500, True),
    ]
    for index, (got, want) in enumerate(cases, 1):
        assert got == want, (index, got, want)
    bad = (
        lambda: budget(replace(h.lengths, extra_nominal=-1)),
        lambda: budget(h.lengths, n=0),
        lambda: review((h, replace(m, rank=h.rank), l), "focus"),
        lambda: review((h, replace(m, deadline=1001), l), "focus"),
    )
    for test in bad:
        try:
            test()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid classroom input accepted")

    combos = 0
    for n, d, cap_n, cap_d, total in product((1, 2, 4), (1, 2, 4), range(3), range(3), range(5)):
        static, taken, upper = budget(Lengths(1, 1, cap_n, cap_d, total), n, d)
        brute = [static + a*n + b*d for a, b in product(range(cap_n+1), range(cap_d+1))
                 if a+b <= total]
        assert sum(taken) <= total and taken[0] <= cap_n and taken[1] <= cap_d
        assert upper == max(brute)
        combos += 1
    print(f"PASS: {len(cases)+len(bad)} fixed checks and {combos} expense envelopes")
    print("focus wait ledger:", ladder)
    print("sync scope:", review(streams, "sync"))
    print("synthetic finite trace:", trace)


if __name__ == "__main__":
    check()
