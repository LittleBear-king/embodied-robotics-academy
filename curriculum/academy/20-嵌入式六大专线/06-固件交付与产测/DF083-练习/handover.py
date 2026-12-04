"""Classify synthetic before/after observations, never infer cause or disposition."""
from collections import defaultdict
from dataclasses import dataclass

CHANNELS = ("package", "appearance", "function")


@dataclass(frozen=True)
class Observation:
    event: str
    side: str
    channel: str
    target: str
    method: str
    observed: bool


def label(x):
    return type(x) is str and bool(x) and x == x.strip()


def mark(flags):
    if not flags:
        return "unknown"
    if len(flags) > 1:
        return "mixed"
    return "seen" if True in flags else "clear_report"


def compare(pre, post):
    if "mixed" in (pre, post):
        return "resolve_mixed"
    if pre == "seen":
        return "prior_observed"
    if post != "seen":
        return "no_positive_witness"
    return ("newly_observed_between_checks" if pre == "clear_report"
            else "first_observed_receiving_gap")


def evaluate(rows, item, parcel, methods):
    if (not label(item) or not label(parcel) or item == parcel
            or methods.keys() != set(CHANNELS) or any(not label(v) for v in methods.values())):
        raise ValueError("invalid synthetic target or method contract")
    seen, accepted, rejected, dup = {}, defaultdict(set), [], 0
    for row in rows:
        if (not isinstance(row, Observation) or not label(row.event)
                or row.side not in ("dispatch", "receive") or row.channel not in CHANNELS
                or not label(row.target) or not label(row.method)
                or type(row.observed) is not bool):
            raise ValueError("invalid synthetic observation")
        if row.event in seen:
            if row != seen[row.event]:
                raise ValueError("event identity changed")
            dup += 1
            continue
        seen[row.event] = row
        target = parcel if row.channel == "package" else item
        if row.target != target or row.method != methods[row.channel]:
            rejected.append(row.event)
            continue
        accepted[row.channel, row.side].add(row.observed)

    matrix = []
    for channel in CHANNELS:
        d = mark(accepted[channel, "dispatch"])
        r = mark(accepted[channel, "receive"])
        matrix.append((channel, d, r, compare(d, r)))
    return tuple(matrix), dup, tuple(sorted(rejected))
