"""Paper-only evidence binding. A reviewable record is not a release."""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    key: tuple[str, str, int]
    attempt: int
    params: str
    station: str
    checks: tuple[str, ...]


@dataclass(frozen=True)
class Receipt:
    event: str
    key: tuple[str, str, int]
    attempt: int
    params: str
    station: str
    check: str
    outcome: str


def label(x):
    return type(x) is str and bool(x) and x == x.strip()


def nonnegative(x):
    return type(x) is int and x >= 0


def identity(key, attempt, params, station):
    return (type(key) is tuple and len(key) == 3 and label(key[0])
            and label(key[1]) and nonnegative(key[2]) and nonnegative(attempt)
            and label(params) and label(station))


def review(plans, receipts):
    planned = {}
    for p in plans:
        if (not isinstance(p, Plan) or
                not identity(p.key, p.attempt, p.params, p.station) or
                type(p.checks) is not tuple or not p.checks or
                any(not label(x) for x in p.checks) or
                len(set(p.checks)) != len(p.checks) or p.key in planned):
            raise ValueError("invalid or non-unique plan")
        planned[p.key] = p

    received, orphans, duplicates = {}, [], 0
    issues, slots = defaultdict(set), defaultdict(list)
    for r in receipts:
        if (not isinstance(r, Receipt) or not label(r.event) or
                not identity(r.key, r.attempt, r.params, r.station) or
                not label(r.check) or r.outcome not in ("pass", "fail", "invalid")):
            raise ValueError("invalid receipt")
        if r.event in received:
            if received[r.event] != r:
                raise ValueError("conflicting receipt identity")
            duplicates += 1
            continue
        received[r.event] = r
        p = planned.get(r.key)
        if p is None:
            orphans.append(r.event)
        elif ((r.attempt, r.params, r.station) != (p.attempt, p.params, p.station)
              or r.check not in p.checks):
            issues[r.key].add("identity_mismatch")
        else:
            slots[(r.key, r.check)].append(r.outcome)

    result = []
    for key, p in sorted(planned.items()):
        cells = []
        for check in sorted(p.checks):
            entries = slots[(key, check)]
            if not entries:
                outcome = "missing"
            elif len(entries) != 1:
                outcome = "collision"
                issues[key].add("slot_collision")
            else:
                outcome = entries[0]
                if outcome == "invalid":
                    issues[key].add("invalid_check")
            cells.append((check, outcome))
        states = {s for _, s in cells}
        state = ("hold" if issues[key] else "negative" if "fail" in states else
                 "incomplete" if "missing" in states else "reviewable")
        result.append((key, state, tuple(cells), tuple(sorted(issues[key]))))
    return tuple(result), duplicates, tuple(sorted(orphans))
