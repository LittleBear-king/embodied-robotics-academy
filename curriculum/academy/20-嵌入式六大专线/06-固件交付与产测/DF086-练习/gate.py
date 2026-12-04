"""Static synthetic gate. Never schedules, deploys, stops, or rolls back anything."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Evidence:
    event: str
    release: str
    stage: str
    pair: str
    group: str
    outcome: str


def label(x):
    return type(x) is str and bool(x) and x.strip() == x


def gate(pairs, rows, release, stage, tolerance):
    scope = set(pairs)
    if (not scope or len(scope) != len(pairs) or any(not label(x) for x in pairs)
            or not label(release) or not label(stage)
            or type(tolerance) is not F or not 0 <= tolerance <= 1):
        raise ValueError("invalid synthetic stage contract")
    events, slots, rejected, duplicate = {}, defaultdict(list), [], 0
    for r in rows:
        if (not isinstance(r, Evidence) or
                any(not label(x) for x in (r.event, r.release, r.stage, r.pair)) or
                r.group not in ("new", "reference") or r.outcome not in ("ok", "soft", "hard")):
            raise ValueError("invalid synthetic observation")
        if r.event in events:
            if events[r.event] != r:
                raise ValueError("conflicting event identity")
            duplicate += 1
            continue
        events[r.event] = r
        if (r.release, r.stage) != (release, stage) or r.pair not in scope:
            rejected.append(r.event)
            continue
        slots[r.pair, r.group].append(r.outcome)

    complete = sum(len(slots[p, "new"]) == len(slots[p, "reference"]) == 1 for p in pairs)
    collided = tuple(sorted(key for key, values in slots.items() if len(values) > 1))
    audit = complete, duplicate, tuple(sorted(rejected)), collided
    if any("hard" in values for values in slots.values()):
        return ("stop_hard", None, *audit)
    if collided:
        return ("hold_evidence", None, *audit)

    bounds = {}
    for group in ("new", "reference"):
        known = [values[0] for p in pairs if (values := slots[p, group])]
        adverse = known.count("soft")
        bounds[group] = adverse, adverse + len(pairs) - len(known)
    nlo, nhi = bounds["new"]
    rlo, rhi = bounds["reference"]
    interval = F(nlo-rhi, len(pairs)), F(nhi-rlo, len(pairs))
    state = ("stop_bound" if interval[0] > tolerance else
             "hold_incomplete" if complete != len(pairs) else "ready_for_review")
    return (state, interval, *audit)
