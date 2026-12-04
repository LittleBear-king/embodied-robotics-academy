"""Synthetic status evidence only. No I/O, controls, tests of live systems, or diagnosis."""
from collections import defaultdict
from dataclasses import dataclass

STAGES = ("local", "service", "arrival", "return")


@dataclass(frozen=True)
class Observation:
    event: str
    subject: str
    epoch: int
    stage: str
    tick: int
    positive: bool


def label(value):
    return type(value) is str and bool(value) and value.strip() == value


def nonnegative(value):
    return type(value) is int and value >= 0


def diagnose(rows, subject, epoch, window):
    if (not label(subject) or not nonnegative(epoch) or type(window) is not tuple
            or len(window) != 2 or any(not nonnegative(t) for t in window)
            or window[0] > window[1]):
        raise ValueError("invalid paper evidence context")
    seen, accepted, rejected = {}, defaultdict(set), []
    duplicate = 0
    for r in rows:
        if (not isinstance(r, Observation) or not label(r.event) or not label(r.subject)
                or not nonnegative(r.epoch) or not nonnegative(r.tick)
                or r.stage not in STAGES or type(r.positive) is not bool):
            raise ValueError("invalid observation")
        if r.event in seen:
            if seen[r.event] != r:
                raise ValueError("conflicting event ID")
            duplicate += 1
            continue
        seen[r.event] = r
        if (r.subject, r.epoch) != (subject, epoch) or not window[0] <= r.tick <= window[1]:
            rejected.append(r.event)
            continue
        accepted[r.stage].add(r.positive)
    names = {frozenset(): "unknown", frozenset((True,)): "yes",
             frozenset((False,)): "no", frozenset((True, False)): "mixed"}
    matrix = tuple((s, names[frozenset(accepted[s])]) for s in STAGES)
    first = next(((stage, state) for stage, state in matrix if state != "yes"), None)
    return first, matrix, duplicate, tuple(sorted(rejected))
