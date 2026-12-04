"""Synthetic slot and policy arithmetic; no transport, runtime control, or I/O."""
from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class Window:
    begin: int
    end: int
    quota: int


@dataclass(frozen=True)
class Plan:
    cycle: tuple = (0, 100)
    protection: tuple = ((0, 37), (37, 40), (45, 65), (65, 70), (94, 100))
    diagnostics: tuple = (Window(40, 45, 5), Window(70, 94, 12))
    current_evidence: Optional[bool] = True
    mode: str = "normal"
    next_review: Optional[int] = 140
    defer_limit: int = 1


@dataclass(frozen=True)
class Request:
    key: str
    rank: int
    ready: int
    deadline: int
    full: int
    compact: Optional[int] = None


def validate(p, requests):
    if len(p.cycle) != 2 or any(type(x) is not int for x in p.cycle):
        raise ValueError("invalid classroom cycle")
    lo, hi = p.cycle
    if lo < 0 or hi <= lo or type(p.defer_limit) is not int or p.defer_limit < 0:
        raise ValueError("invalid classroom limits")
    if p.next_review is not None and (type(p.next_review) is not int or p.next_review < hi):
        raise ValueError("future review outside teaching horizon")
    terms = p.protection + tuple((w.begin, w.end) for w in p.diagnostics)
    for a, b in terms:
        if type(a) is not int or type(b) is not int or not lo <= a < b <= hi:
            raise ValueError("invalid interval")
    listed = sorted(terms)
    if any(x[1] > y[0] for x, y in zip(listed, listed[1:])):
        raise ValueError("overlap in reservation map")
    for w in p.diagnostics:
        if type(w.quota) is not int or not 0 <= w.quota <= w.end - w.begin:
            raise ValueError("invalid window quota")
    if len({r.key for r in requests}) != len(requests):
        raise ValueError("duplicate diagnostic identity")
    for r in requests:
        if any(type(x) is not int for x in (r.rank, r.ready, r.deadline, r.full)):
            raise ValueError("bad classroom request fields")
        if min(r.ready, r.deadline) < 0 or r.full <= 0:
            raise ValueError("invalid request budget")
        if r.compact is not None and (type(r.compact) is not int or not 0 < r.compact < r.full):
            raise ValueError("invalid approved compact form")


def schedule(p, requests):
    validate(p, requests)
    order = sorted(requests, key=lambda r: (r.rank, r.ready, r.key))
    if p.mode not in ("normal", "constrained", "closed") or p.current_evidence is not True:
        return tuple((r.key, "withheld_unproved_mode", None) for r in order)
    if p.mode == "closed":
        return tuple((r.key, "withheld_closed", None) for r in order)

    windows = sorted(p.diagnostics, key=lambda w: w.begin)
    cursor = [w.begin for w in windows]
    remaining = [w.quota for w in windows]
    results = []
    deferred = 0
    for r in order:
        forms = []
        if p.mode == "normal":
            forms.append(("full", r.full))
        if r.compact is not None:
            forms.append(("compact_only", r.compact))
        choice = None
        for state, cost in forms:
            for i, w in enumerate(windows):
                start = max(cursor[i], r.ready)
                finish = start + cost
                if cost <= remaining[i] and finish <= w.end and finish <= r.deadline:
                    cursor[i] = finish
                    remaining[i] -= cost
                    choice = (state, (start, finish))
                    break
            if choice is not None:
                break
        if choice is None:
            optimistic = r.compact if r.compact is not None else r.full
            if max(p.cycle[0], r.ready) + optimistic > r.deadline:
                choice = ("already_too_late", None)
            elif p.next_review is None:
                choice = ("future_unproved", None)
            elif max(p.next_review, r.ready) + optimistic > r.deadline:
                choice = ("future_too_late", None)
            elif deferred >= p.defer_limit:
                choice = ("defer_capacity_reached", None)
            else:
                choice = ("deferred_not_booked", None)
                deferred += 1
        results.append((r.key, *choice))
    return tuple(results)


def fixture():
    return (
        Request("event", 1, 5, 84, 7, 3),
        Request("detail", 2, 20, 94, 16, 5),
        Request("routine", 3, 70, 94, 8, 4),
        Request("late", 4, 85, 145, 6, 3),
        Request("expiring", 5, 85, 105, 6, 3),
        Request("extra", 6, 85, 180, 6, 3),
    )


def check():
    p, rows = Plan(), fixture()
    event, detail, routine, late, expiring, extra = rows
    base = schedule(p, rows)
    constrained = schedule(replace(p, mode="constrained"), rows)
    cases = [
        (base, (("event", "full", (70, 77)), ("detail", "compact_only", (40, 45)),
                ("routine", "compact_only", (77, 81)), ("late", "deferred_not_booked", None),
                ("expiring", "future_too_late", None), ("extra", "defer_capacity_reached", None))),
        (constrained[:4], (("event", "compact_only", (40, 43)),
                          ("detail", "compact_only", (70, 75)),
                          ("routine", "compact_only", (75, 79)),
                          ("late", "compact_only", (85, 88)))),
        (schedule(replace(p, mode="closed"), rows)[0], ("event", "withheld_closed", None)),
        (schedule(replace(p, mode="unknown"), rows)[0], ("event", "withheld_unproved_mode", None)),
        (schedule(replace(p, current_evidence=None), rows)[0], ("event", "withheld_unproved_mode", None)),
        (schedule(p, (Request("edge", 1, 40, 45, 5),))[0], ("edge", "full", (40, 45))),
        (schedule(p, (Request("edge", 1, 41, 45, 5),))[0], ("edge", "already_too_late", None)),
        (schedule(p, (Request("edge", 1, 0, 45, 6),))[0], ("edge", "future_too_late", None)),
        (schedule(p, (Request("quota", 1, 0, 200, 13),))[0], ("quota", "deferred_not_booked", None)),
        (schedule(replace(p, next_review=None), (Request("quota", 1, 0, 200, 13),))[0],
         ("quota", "future_unproved", None)),
        (schedule(p, (Request("only-detail", 1, 0, 150, 10),))[0],
         ("only-detail", "full", (70, 80))),
        (schedule(replace(p, mode="constrained"), (Request("only-detail", 1, 0, 150, 10),))[0],
         ("only-detail", "deferred_not_booked", None)),
        (schedule(p, (replace(late, full=13, deadline=143),))[0],
         ("late", "compact_only", (85, 88))),
        (schedule(p, (replace(late, ready=100, deadline=143),))[0],
         ("late", "deferred_not_booked", None)),
        (schedule(p, (replace(late, ready=100, deadline=142),))[0],
         ("late", "future_too_late", None)),
        (schedule(p, tuple(reversed(rows))), base),
    ]
    for n, (got, want) in enumerate(cases, 1):
        assert got == want, (n, got, want)
    malformed = (
        (replace(p, diagnostics=(Window(35, 45, 5),)), rows),
        (replace(p, diagnostics=(Window(40, 45, 6),)), rows),
        (replace(p, next_review=99), rows),
        (p, rows + (event,)),
        (p, (replace(detail, compact=16),)),
        (p, (replace(detail, full=0),)),
    )
    for pp, rr in malformed:
        try:
            schedule(pp, rr)
        except ValueError:
            pass
        else:
            raise AssertionError((pp, rr))
    from itertools import product
    combinations = 0
    for window_size, quota, readiness, cost, cutoff in product(
        (4, 5), (2, 4), (39, 40, 41, 44), (1, 2, 3, 4, 5, 6), (42, 44, 46, 150)
    ):
        w = Window(40, 40 + window_size, quota)
        s = replace(p, diagnostics=(w,))
        r = Request("enumerated", 1, readiness, cutoff, cost)
        _, state, allocation = schedule(s, (r,))[0]
        possible = [(x, x + cost) for x in range(w.begin, w.end)
                    if x >= readiness and x + cost <= min(cutoff, w.end) and cost <= quota]
        assert (state == "full") == bool(possible)
        if possible:
            assert allocation == possible[0]
        combinations += 1
    print(f"PASS: {len(cases)+len(malformed)} fixed checks and {combinations} tiny-window comparisons")
    print("normal:", base)
    print("constrained:", constrained)


if __name__ == "__main__":
    check()
