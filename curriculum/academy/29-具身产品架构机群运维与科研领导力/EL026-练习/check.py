"""Finite, invented booklet handout batches, no real data."""
from collections import Counter, defaultdict

ROSTERS = {"I": {"A", "B"}, "II": {"A", "C"}}
# batch, desk, event slot, reporting slot, verdict
CARDS = (
    ("I", "A", 1, 1, "complete"),
    ("I", "B", 1, 4, "complete"),
    ("II", "A", 3, 3, "mismatch"),
    ("II", "C", 3, 4, "complete"),
    ("II", "C", 3, 4, "complete"),
    ("II", "B", 3, 3, "complete"),
    ("?", "A", 3, 3, "complete"),
)

def state(batch, event_cut, asof, cards=CARDS):
    values = defaultdict(set)
    exceptions = Counter()
    for b, desk, event, heard, verdict in cards:
        if event > event_cut or heard > asof:
            continue
        if b not in ROSTERS:
            exceptions["unknown batch"] += 1
        elif b == batch:
            if desk not in ROSTERS[batch]:
                exceptions["outside roster"] += 1
            else:
                if verdict in values[desk]:
                    exceptions["repeated verdict"] += 1
                values[desk].add(verdict)
    states = {}
    for desk in sorted(ROSTERS[batch]):
        ds = values[desk]
        states[desk] = ("unknown" if not ds else
                        "conflict" if len(ds) > 1 else next(iter(ds)))
    return states, dict(exceptions)

def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

check("I as known at 3", state("I", 3, 3)[0], {"A": "complete", "B": "unknown"})
check("II as known at 3", state("II", 3, 3)[0], {"A": "mismatch", "C": "unknown"})
check("late I belongs to I", state("I", 3, 4)[0], {"A": "complete", "B": "complete"})
check("late II belongs to II", state("II", 3, 4)[0], {"A": "mismatch", "C": "complete"})
check("II event later than cutoff", state("II", 2, 4)[0], {"A": "unknown", "C": "unknown"})
check("II exceptions remain explicit", state("II", 3, 4)[1],
      {"outside roster": 1, "unknown batch": 1, "repeated verdict": 1})
check("same desk can differ by batch",
      (state("I", 3, 4)[0]["A"], state("II", 3, 4)[0]["A"]), ("complete", "mismatch"))
with_conflict = CARDS + (("I", "A", 1, 4, "mismatch"),)
check("same checkpoint opposing verdicts", state("I", 3, 4, with_conflict)[0]["A"], "conflict")
check("later verdict does not rewrite as-known then", state("I", 3, 3, with_conflict)[0]["A"], "complete")
check("frozen II denominator", len(state("II", 3, 3)[0]), 2)
check("fixture not modified", len(CARDS), 7)
