"""Exhaustive checks of a fixed paper-only readiness exercise."""
from itertools import product

P, F, U = "P", "F", "?"
ORDER = ("locate", "explain", "correct", "joined")


def assess(vector):
    prefix = 0
    for value in vector[:3]:
        if value != P:
            break
        prefix += 1
    state = F if F in vector else P if prefix == 3 and vector[3] == P else U
    return prefix, state


def reference(vector):
    prefix = max(k for k in range(4) if all(vector[i] == P for i in range(k)))
    state = {0: F, 1: U, 2: P}[min({P: 2, F: 0, U: 1}[v] for v in vector)]
    return prefix, state


def evidence(records):
    vector, reasons = [], []
    for key in ORDER:
        matches = {value for name, edition, value in records if name == key and edition == "green"}
        if len(matches) == 1:
            vector.append(next(iter(matches)))
            reasons.append("record")
        else:
            vector.append(U)
            reasons.append("conflict" if matches else "no-matching-record")
    return tuple(vector), tuple(reasons)


def equal(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label}: {actual!r} != {expected!r}")


count = 0
for vector in product((P, F, U), repeat=4):
    equal(assess(vector), reference(vector), f"vector {vector}")
    count += 1

base = tuple((key, "green", P) for key in ORDER)
cases = (
    ("closed", base, (3, P), "record", 3),
    ("missing-explanation", base[:1] + base[2:], (1, U), "no-matching-record", 1),
    ("failed-explanation", base[:1] + (("explain", "green", F),) + base[2:], (1, F), "record", 1),
    ("mixed-edition", (("locate", "orange", P),) + base[1:], (0, U), "no-matching-record", 0),
    ("joint-counterexample", base[:3] + (("joined", "green", F),), (3, F), "record", 3),
    ("joint-conflict", base + (("joined", "green", F),), (3, U), "conflict", 3),
    ("separate-only", base[:3], (3, U), "no-matching-record", 3),
    ("duplicated-copy", base + base[:1], (3, P), "record", 0),
)
for name, records, result, reason, index in cases:
    vector, reasons = evidence(records)
    equal(assess(vector), result, name)
    equal(reasons[index], reason, name)
    equal(evidence(tuple(reversed(records))), (vector, reasons), name + " reversed")
    print(f"{name}: prefix={result[0]} overall={result[1]} reason={reason}")
print(f"independent comparisons: {count}")
