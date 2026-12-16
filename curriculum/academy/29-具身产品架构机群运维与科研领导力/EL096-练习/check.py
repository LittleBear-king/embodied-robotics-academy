"""Integer slots in a fictional paper exhibit; no outside inputs."""
from itertools import product

WINDOWS = ((0, 0), (0, 1), (0, 4), (1, 2), (1, 3), (2, 4), (3, 4), (4, 4))
TARGET = (2, 9)
DIRECTORY = {"A": (0, 6), "B": (4, 10)}
GLOSSARY = {"u": (0, 5), "v": (5, 10)}
CLAIMS = (
    ("A", "u", "normal", "+", (0, 5)),
    ("A", "u", "appendix", "+", (0, 5)),
    ("A", "v", "normal", "+", (5, 10)),
    ("A", "v", "appendix", "-", (5, 10)),
    ("B", "u", "normal", "+", (4, 10)),
    ("B", "u", "appendix", "?", (4, 10)),
    ("B", "v", "normal", "+", (5, 10)),
    ("B", "v", "appendix", "?", (5, 6)),
    ("B", "v", "appendix", "+", (6, 10)),
)


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def intersection(*windows):
    return set(range(max(left for left, _ in windows), min(right for _, right in windows)))


def direct(*windows):
    return {t for t in range(*windows[0]) if all(a <= t < b for a, b in windows[1:])}


def coverage(claims, task):
    certain = {t: set() for t in range(*TARGET)}
    possible = {t: set() for t in certain}
    for d, g, use, judgement, evidence in claims:
        if use != task or judgement == "-":
            continue
        for slot in intersection(TARGET, DIRECTORY[d], GLOSSARY[g], evidence):
            possible[slot].add((d, g))
            if judgement == "+":
                certain[slot].add((d, g))
    return ({t for t, options in certain.items() if options},
            {t for t, options in certain.items() if len(options) >= 2},
            {t for t, options in possible.items() if options})


count = 0
for inputs in product(WINDOWS, repeat=4):
    equal(intersection(*inputs), direct(*inputs), f"half-open windows {inputs}")
    count += 1

normal = coverage(CLAIMS, "normal")
appendix = coverage(CLAIMS, "appendix")
equal(normal, (set(range(2, 9)), {4, 5}, set(range(2, 9))), "normal exercise")
equal(appendix, ({2, 3, 4, 6, 7, 8}, set(), set(range(2, 9))), "appendix exercise")
equal(coverage(CLAIMS + CLAIMS, "appendix"), appendix, "repeated records")
equal(coverage(tuple(reversed(CLAIMS)), "normal"), normal, "record order")
equal(intersection((2, 5), (5, 9)), set(), "adjacent")
equal(intersection((2, 9), (5, 5)), set(), "empty")
equal(intersection((2, 5)) | intersection((5, 9)), set(range(2, 9)), "adjacent union")
keys = {(d, g, use) for d, g, use, _, _ in CLAIMS}
equal(("v", "A", "appendix") in keys, False, "reversed lookup is not inferred")
print(f"independent intersections: {count}")
print("normal guaranteed:", sorted(normal[0]), "overlap:", sorted(normal[1]))
print("appendix guaranteed:", sorted(appendix[0]), "potential:", sorted(appendix[2]))
print("adjacency, empty windows, reverse lookup, copies and record order checked")
