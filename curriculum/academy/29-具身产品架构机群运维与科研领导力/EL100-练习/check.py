"""Deterministic paper-only capstone rubric, with no external inputs."""
from itertools import product

P, F, U = "+", "-", "?"
MARKS = (P, F, U)
STATUS = ("revision", "evidence-pending", "paper-pass")
RANK = {F: 0, U: 1, P: 2}
PAIR = (
    (P, U, U),
    (U, F, U),
    (U, U, U),
)


def equal(left, right, description):
    if left != right:
        raise ValueError(f"{description}: {left!r} != {right!r}")


def decision(marks, presentation=(0, 0)):
    if len(marks) != 4 or not set(marks).issubset(MARKS):
        raise ValueError("four valid hard gates required")
    note = tuple(presentation)
    if len(note) != 2 or any(value not in (0, 1, 2) for value in note):
        raise ValueError("two valid feedback levels required")
    if F in marks:
        return STATUS[0], note
    if U in marks:
        return STATUS[1], note
    return STATUS[2], note


def merge(a, b):
    return tuple(x if x == y else U for x, y in zip(a, b))


def merge_reference(a, b):
    return tuple(PAIR[MARKS.index(a[i])][MARKS.index(b[i])] for i in range(4))


vectors = tuple(product(MARKS, repeat=4))
for marks in vectors:
    reference = STATUS[min(RANK[m] for m in marks)]
    equal(decision(marks)[0], reference, "one review")
    for feedback in product(range(3), repeat=2):
        equal(decision(marks, feedback), (reference, feedback), "feedback cannot offset hard gates")

for a, b in product(vectors, repeat=2):
    equal(merge(a, b), merge_reference(a, b), "two reviews, independent table")
    equal(merge(a, b), merge(b, a), "reviewer swap")

equal(decision((P, P, P, P))[0], "paper-pass", "limited pass")
equal(decision((P, F, P, P), (2, 2))[0], "revision", "noncompensating rubric")
equal(decision((P, P, P, U))[0], "evidence-pending", "transfer unanswered")
equal(decision(merge((P, P, P, P), (P, P, F, P)))[0], "evidence-pending", "conflicting reviews")
equal(decision((P, P, F, P))[0], "revision", "independently verified counterexample")
print(f"hard-gate decisions: {len(vectors)}; two-review comparisons: {len(vectors) ** 2}")
print("feedback independence, review order, missing transfer and counterexample checked")
