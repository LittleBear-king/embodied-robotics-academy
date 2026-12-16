A = ("topic", "A")
M = ("map", "A")
I = ("index", "A")
P = ("panel", "A")
R = ("receipt", "A")
RULES = {M: (A,), I: (A,), P: (M, I), R: (P,)}

def eligibility(seen, *, forecast=False):
    have = set(seen)
    can = set()
    while True:
        added = {job for job, need in RULES.items()
                 if job not in have and set(need) <= have}
        if not forecast or not added:
            return tuple(sorted(can if forecast else added))
        can.update(added)
        have.update(added)

cases = [
    ([], False, ()), ([A], False, (I, M)),
    ([A, M], False, (I,)), ([A, I], False, (M,)),
    ([A, M, ("index", "B")], False, (I,)),
    ([A, M, I], False, (P,)), ([A, M, I, P], False, (R,)),
    ([A, M, I, P, R], False, ()),
    ([A], True, (I, M, P, R)), ([("topic", "B")], True, ()),
]
for i, (evidence, future, expected) in enumerate(cases, 1):
    actual = eligibility(evidence, forecast=future)
    if actual != expected:
        raise RuntimeError((i, actual, expected))
    print(i, ",".join(word for word, _ in actual) or "-")
