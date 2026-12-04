"""Inert lifecycle evidence exercise; no key, firmware, or media operations."""
from collections import defaultdict
from dataclasses import dataclass

EXPECTED = {
    "distribution": "unlisted",
    "acceptance": "reject_observed",
    "signing": "retired_verified",
    "archive": "retained_restricted",
}


@dataclass(frozen=True)
class Evidence:
    event: str
    release: str
    epoch: int
    lane: str
    target: str
    status: str


def label(x):
    return type(x) is str and bool(x) and x == x.strip()


def index(x):
    return type(x) is int and x >= 0


def assess(release, epoch, planned, rows):
    if (not label(release) or not index(epoch)
            or any(type(x) is not tuple or len(x) != 2 or x[0] not in EXPECTED
                   or not label(x[1]) for x in planned)
            or len(set(planned)) != len(planned)
            or {lane for lane, _ in planned} != EXPECTED.keys()):
        raise ValueError("invalid paper lifecycle scope")
    plan = set(planned)
    events, observed, rejected = {}, defaultdict(list), []
    duplicate = 0

    for r in rows:
        if (not isinstance(r, Evidence) or not label(r.event) or not label(r.release)
                or not index(r.epoch) or r.lane not in EXPECTED or not label(r.target)
                or r.status not in ("announcement", "active", EXPECTED[r.lane])):
            raise ValueError("invalid paper lifecycle evidence")
        if r.event in events:
            if r != events[r.event]:
                raise ValueError("paper event identity conflict")
            duplicate += 1
            continue
        events[r.event] = r
        if (r.release, r.epoch) != (release, epoch) or (r.lane, r.target) not in plan:
            rejected.append(r.event)
        else:
            observed[r.lane, r.target].append(r.status)

    matrix = []
    for lane, target in sorted(plan):
        statuses = observed[lane, target]
        state = "missing" if not statuses else statuses[0] if len(statuses) == 1 else "conflicting"
        matrix.append((lane, target, state))
    outcome = "ready_for_review" if all(status == EXPECTED[lane] for lane, _, status in matrix) else "hold"
    return outcome, tuple(matrix), duplicate, tuple(sorted(rejected))
