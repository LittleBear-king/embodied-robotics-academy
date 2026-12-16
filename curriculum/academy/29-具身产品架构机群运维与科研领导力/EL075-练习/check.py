from itertools import permutations

JOBS = {"A": (2, 2, 1), "B": (3, 4, 5), "C": (1, 3, 2)}

def score(order):
    if tuple(sorted(order)) != tuple(JOBS):
        raise ValueError("not a permutation of the fixture")
    t = 0
    changes = []
    for task in order:
        duration, due, weight = JOBS[task]
        t += duration
        changes.append((t - due, weight))
    return (max(max(late, 0) for late, _ in changes),
            sum(max(late, 0) * weight for late, weight in changes),
            sum(late > 0 for late, _ in changes))

expected = {
    "ABC": (3, 11, 2), "ACB": (2, 10, 1),
    "BAC": (3, 9, 2), "BCA": (4, 6, 2),
    "CAB": (2, 11, 2), "CBA": (4, 4, 1),
}
actual = {"".join(p): score(p) for p in permutations(JOBS)}
if actual != expected:
    raise RuntimeError((actual, expected))
for name, metrics in actual.items():
    print(name, *metrics)
best = tuple(tuple(k for k, v in actual.items()
                   if v[i] == min(a[i] for a in actual.values()))
             for i in range(3))
if best != (("ACB", "CAB"), ("CBA",), ("ACB", "CBA")):
    raise RuntimeError(best)
print("minimizers", best)
try:
    score("ABB")
except ValueError:
    print("invalid permutation rejected")
else:
    raise RuntimeError("invalid order accepted")
