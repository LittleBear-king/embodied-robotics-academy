"""Offline paper observations. No telemetry collection or connected services."""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Slot:
    key: tuple[str, int, int]
    deadline: int
    expected: bool


@dataclass(frozen=True)
class Event:
    event: str
    key: tuple[str, int, int]
    arrived: int
    report: str


def label(x):
    return type(x) is str and bool(x) and x == x.strip()


def count(x):
    return type(x) is int and x >= 0


def key_ok(key):
    return type(key) is tuple and len(key) == 3 and label(key[0]) and count(key[1]) and count(key[2])


def snapshot(plan, rows, as_of):
    if not count(as_of):
        raise ValueError("invalid paper cutoff")
    planned = {}
    for p in plan:
        if (not isinstance(p, Slot) or not key_ok(p.key) or p.key in planned
                or not count(p.deadline) or p.deadline < p.key[-1] or type(p.expected) is not bool):
            raise ValueError("invalid or duplicate paper plan")
        planned[p.key] = p

    events, accepted = {}, defaultdict(list)
    orphan, unexpected, late = [], [], []
    repeat = future = 0
    labels = {"normal": "reported_normal", "alarm": "reported_alarm", "invalid": "invalid_report"}
    for r in rows:
        if (not isinstance(r, Event) or not label(r.event) or not key_ok(r.key)
                or not count(r.arrived) or r.arrived < r.key[-1] or r.report not in labels):
            raise ValueError("invalid paper receipt")
        if r.arrived > as_of:
            future += 1
            continue
        if r.event in events:
            if r != events[r.event]:
                raise ValueError("event identity conflict in the visible snapshot")
            repeat += 1
            continue
        events[r.event] = r
        p = planned.get(r.key)
        if p is None:
            orphan.append(r.event)
        elif not p.expected:
            unexpected.append(r.event)
        else:
            accepted[r.key].append(r)
            if r.arrived > p.deadline:
                late.append(r.event)

    result = []
    for key, p in sorted(planned.items()):
        present = accepted[key]
        if as_of < key[-1]:
            state = "not_due_yet"
        elif not p.expected:
            state = "not_expected"
        elif len(present) > 1:
            state = "ambiguous"
        elif len(present) == 1:
            state = labels[present[0].report]
        else:
            state = "pending" if as_of < p.deadline else "missing"
        result.append((key, state))
    return tuple(result), (repeat, future, tuple(sorted(orphan)),
                           tuple(sorted(unexpected)), tuple(sorted(late)))
