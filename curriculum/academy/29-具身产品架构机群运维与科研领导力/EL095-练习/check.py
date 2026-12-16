"""Standalone paper-exhibit decision exercise; no external I/O."""
from itertools import product

FIELDS = ("difficulty", "alternative", "falsifier", "scope")
TARGET = ("paper-v1", "first-reader", "closed-materials")
P, F, U = "support", "counterexample", "unknown"


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def decision(vector):
    if F in vector:
        return "revise"
    if U in vector:
        return "seek-evidence"
    return "bounded-exercise"


def reference(vector):
    worst = min(dict(zip((F, U, P), range(3)))[item] for item in vector)
    return ("revise", "seek-evidence", "bounded-exercise")[worst]


def summarize(rows):
    states, reasons = [], []
    for field in FIELDS:
        exact = {status for key, signature, status in rows if key == field and signature == TARGET}
        if not exact:
            states.append(U)
            reasons.append("no-matching-evidence")
        elif len(exact) > 1:
            states.append(U)
            reasons.append("conflicting-records")
        else:
            states.append(next(iter(exact)))
            reasons.append("single-judgement")
    return tuple(states), tuple(reasons)


count = 0
for statuses in product((P, F, U), repeat=4):
    equal(decision(statuses), reference(statuses), f"status {statuses}")
    count += 1

base = tuple((key, TARGET, P) for key in FIELDS)
alternative_counter = ("alternative", TARGET, F)
variants = (
    ("bounded", base, "bounded-exercise", 3, "single-judgement"),
    ("scope-missing", base[:3], "seek-evidence", 3, "no-matching-evidence"),
    ("non-comparable", base[:1] + (alternative_counter,) + base[2:], "revise", 1, "single-judgement"),
    ("falsifier-conflict", base + (("falsifier", TARGET, F),), "seek-evidence", 2, "conflicting-records"),
    ("outside-edition", (("difficulty", ("paper-v0", *TARGET[1:]), P),) + base[1:],
     "seek-evidence", 0, "no-matching-evidence"),
    ("outside-role", (("difficulty", (TARGET[0], "designer", TARGET[2]), P),) + base[1:],
     "seek-evidence", 0, "no-matching-evidence"),
    ("outside-materials", (("difficulty", (*TARGET[:2], "hint-seen"), P),) + base[1:],
     "seek-evidence", 0, "no-matching-evidence"),
    ("missing-and-counter", base[:1] + (alternative_counter,) + base[2:3],
     "revise", 3, "no-matching-evidence"),
    ("duplicated-copy", base + base[:1], "bounded-exercise", 0, "single-judgement"),
)

for name, rows, want, index, why in variants:
    vector, reasons = summarize(rows)
    equal(decision(vector), want, name)
    equal(reasons[index], why, name)
    equal(summarize(tuple(reversed(rows))), (vector, reasons), f"{name} row order")
    print(f"{name}: {want}; {why}")
print(f"independent decision comparisons: {count}")
