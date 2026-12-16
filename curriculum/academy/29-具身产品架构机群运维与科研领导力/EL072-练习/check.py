from itertools import product

PAIRS = tuple(product(range(3), repeat=2))
WEIGHTS = (1, 2, 0)

def specification(a, b):
    return (a, b) != (1, 1)

def rule(weights, limit):
    return lambda a, b: weights[a] + weights[b] <= limit

def strict(a, b):
    return WEIGHTS[a] + WEIGHTS[b] < 3

def mismatch(first, second):
    return [pair for pair in PAIRS if first(*pair) != second(*pair)]

good = rule(WEIGHTS, 3)
loose = rule(WEIGHTS, 4)
heavy = rule((1, 3, 0), 3)
patched = lambda a, b: loose(a, b) and not (a == b == 1)
cases = [
    (specification, good, []),
    (specification, loose, [(1, 1)]),
    (good, strict, [(0, 1), (1, 0)]),
    (specification, heavy, [(0, 1), (1, 0)]),
    (heavy, lambda a, b: (1, 3, 0)[a] + (1, 3, 0)[b] < 3, [(1, 2), (2, 1)]),
    (loose, patched, [(1, 1)]),
    (specification, patched, []),
    (loose, rule(WEIGHTS, 4), []),
]
for i, (first, second, expected) in enumerate(cases, 1):
    got = mismatch(first, second)
    if got != expected:
        raise RuntimeError((i, got, expected))
    print(i, got)
