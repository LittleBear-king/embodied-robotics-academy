"""Fixed fictional paper cohorts only; no external inputs."""
from fractions import Fraction
from itertools import product

P, F, U = "+", "-", "?"
BASE = (
    ("A", True, True, True, "blue", P),
    ("B", True, True, True, "blue", F),
    ("C", True, True, True, "blue", P),
    ("D", True, True, True, "blue", U),
    ("E", True, True, True, "blue", U),
    ("F", True, True, False, "blue", U),
    ("G", False, True, True, "blue", P),
    ("H", True, False, True, "blue", P),
    ("I", False, False, True, "gold", P),
)


def equal(a, b, title):
    if a != b:
        raise ValueError(f"{title}: {a!r} != {b!r}")


def classify(rows):
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError("duplicate paper character")
    invited = started = judged = passed = excluded = 0
    for _, eligible, accepted, entry, version, answer in rows:
        if eligible and accepted:
            invited += 1
            if entry and version == "blue":
                started += 1
                judged += answer != U
                passed += answer == P
            elif entry:
                excluded += 1
        elif entry:
            excluded += 1
    return invited, started, judged, passed, excluded


def by_set(rows):
    allowed = {r[0] for r in rows if r[1]} & {r[0] for r in rows if r[2]}
    entered = {r[0] for r in rows if r[3]}
    same = {r[0] for r in rows if r[4] == "blue"}
    final = {r[0] for r in rows if r[5] in (P, F)}
    positive = {r[0] for r in rows if r[5] == P}
    started = allowed & entered & same
    return tuple(map(len, (allowed, started, started & final, started & positive, entered - started)))


def bounds(n, p, missing):
    return (Fraction(p, n), Fraction(p + missing, n)) if n else None


tests = (
    ("base", BASE, (6, 5, 3, 2, 3)),
    ("condition-off", BASE + (("J", True, True, True, "gold", P),), (7, 5, 3, 2, 4)),
    ("extra-no-entry", BASE + (("J", True, True, False, "blue", U),), (7, 5, 3, 2, 3)),
    ("without-effective-entry", BASE[5:], (1, 0, 0, 0, 3)),
    ("known-failure-to-unknown", BASE[:1] + (BASE[1][:-1] + (U,),) + BASE[2:], (6, 5, 2, 2, 3)),
    ("outside-answer-mutated", BASE[:6] + (BASE[6][:-1] + (F,),) + BASE[7:], (6, 5, 3, 2, 3)),
)
for title, rows, want in tests:
    counts = classify(rows)
    equal(counts, want, title)
    equal(by_set(tuple(reversed(rows))), counts, f"{title} independent")
    _, n, a, p, _ = counts
    limits = bounds(n, p, n - a)
    print(title, counts, " to ".join(map(str, limits)) if limits else "undefined")

try:
    classify(BASE + BASE[:1])
except ValueError as error:
    equal(str(error), "duplicate paper character", "duplicate reason")
else:
    raise ValueError("duplicate not rejected")

checked = 0
for marks in product((P, F, U), repeat=4):
    p, u = marks.count(P), marks.count(U)
    completed = [Fraction(p + sum(bits), 4) for bits in product((0, 1), repeat=u)]
    equal(bounds(4, p, u), (min(completed), max(completed)), f"bounds {marks}")
    checked += 1
print(f"bounds classifications: {checked}; duplicate rejected")
