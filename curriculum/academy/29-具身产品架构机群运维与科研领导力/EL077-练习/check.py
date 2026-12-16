ROWS = ((1, 4), (2, 2), (2, 3))
EXPECTED = ((4, 10), (4, 8), (6, 10))

def formula(rows):
    return tuple((a*b, 2*(a+b)) for a, b in rows)

def by_cells(rows):
    values = []
    for a, b in rows:
        cells = {(i, j) for i in range(a) for j in range(b)}
        perimeter = sum((i+di, j+dj) not in cells for i, j in cells
                        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        values.append((len(cells), perimeter))
    return tuple(values)

def milestone(*, plan=True, probe=True, original=EXPECTED, repeat=EXPECTED):
    if not plan:
        return "plan-open"
    if not probe:
        return "probe-open"
    if original is None or len(original) != len(ROWS):
        return "record-open"
    if repeat != original:
        return "repeat-open"
    if original == EXPECTED and original[0][0] == original[1][0] \
            and original[0][1] != original[1][1]:
        return "closed-with-counterexample"
    return "review-open"

cases = [
    ({}, "closed-with-counterexample"),
    ({"plan": False}, "plan-open"),
    ({"probe": False}, "probe-open"),
    ({"original": EXPECTED[:2]}, "record-open"),
    ({"repeat": EXPECTED[:2]}, "repeat-open"),
    ({"original": ((4, 8), (4, 8), (6, 10)),
      "repeat": ((4, 8), (4, 8), (6, 10))}, "review-open"),
]
if formula(ROWS) != EXPECTED or by_cells(ROWS) != EXPECTED:
    raise RuntimeError("two calculation routes disagree")
print("two routes", EXPECTED)
for i, (args, expected) in enumerate(cases, 1):
    actual = milestone(**args)
    if actual != expected:
        raise RuntimeError((i, actual, expected))
    print(i, actual)
