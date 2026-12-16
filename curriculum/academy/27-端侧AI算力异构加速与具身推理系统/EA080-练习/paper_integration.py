from itertools import product

COLORS = {"R", "B"}
DECODE = {10: "R", 20: "B"}
ENCODE = {"R": 10, "B": 20}
EXPECTED = (("A", "R", -2), ("B", "B", 0), ("C", "R", 3), ("D", "B", -1))
BETA = ((20, -2, "D"), (10, 6, "C"), (20, 0, "B"), (10, -4, "A"))


def normalize(rows, beta=False):
    canonical = {}
    for row in rows:
        if len(row) != 3:
            raise ValueError("shape")
        if beta:
            code, half, ident = row
            if type(code) is not int or code not in DECODE:
                raise ValueError("code")
            if type(half) is not int or half % 2:
                raise ValueError("half steps")
            color, score = DECODE[code], half // 2
        else:
            ident, color, score = row
        if (type(ident) is not str or not ident or ident in canonical
                or type(color) is not str or color not in COLORS
                or type(score) is not int or not -3 <= score <= 3):
            raise ValueError("canonical constraints")
        canonical[ident] = color, score
    return canonical


def review(rows, expectation, beta):
    try:
        actual = normalize(rows, beta)
    except ValueError:
        return "format", (), (), (), None
    missing = tuple(sorted(expectation.keys() - actual.keys()))
    foreign = tuple(sorted(actual.keys() - expectation.keys()))
    if missing or foreign:
        return "coverage", missing, foreign, (), None
    mismatch = tuple(k for k in sorted(expectation) if expectation[k] != actual[k])
    return ("content" if mismatch else "pass"), (), (), mismatch, actual


def audit(expected_rows, left, right):
    expected = normalize(expected_rows)
    if not expected:
        raise ValueError("unusable expected fixture")
    a = review(left, expected, False)
    b = review(right, expected, True)
    cross = "skip"
    if a[-1] is not None and b[-1] is not None:
        cross = "same" if a[-1] == b[-1] else "different"
    return a[:-1], b[:-1], cross, a[0] == b[0] == "pass"


def require(value, expected, label):
    if value != expected:
        raise RuntimeError(f"{label}: {value!r} != {expected!r}")


def beta(rows):
    return tuple((ENCODE[c], 2 * x, i) for i, c, x in rows)


def replace(rows, ident, color, score):
    return tuple((i, color, score) if i == ident else (i, c, x) for i, c, x in rows)


def status(result):
    a, b, cross, passed = result
    return a[0], b[0], cross, passed


fixtures = [
    ("baseline", EXPECTED, BETA, ("pass", "pass", "same", True)),
    ("shared_wrong", replace(EXPECTED, "C", "R", 2),
     beta(replace(EXPECTED, "C", "R", 2)), ("content", "content", "same", False)),
    ("bad_color", EXPECTED, ((10, -2, "D"),) + BETA[1:],
     ("pass", "content", "different", False)),
    ("wrong_id", EXPECTED, ((20, -2, "E"),) + BETA[1:],
     ("pass", "coverage", "skip", False)),
    ("duplicate", EXPECTED, BETA + BETA[:1], ("pass", "format", "skip", False)),
    ("odd_half", EXPECTED, BETA[:-1] + ((10, -3, "A"),),
     ("pass", "format", "skip", False)),
    ("reorder", EXPECTED[::-1], BETA[::-1], ("pass", "pass", "same", True)),
]
for name, left, right, expected in fixtures:
    observed = audit(EXPECTED, left, right)
    require(status(observed), expected, name)
    if name == "wrong_id":
        require(observed[1][1:3], (("D",), ("E",)), "coverage details")
    print(name, *status(observed))

for color, score in product(sorted(COLORS), range(-3, 4)):
    row = (("solo", color, score),)
    require(normalize(beta(row), True), normalize(row), "full domain conversion")

TWO = (("L", "R", 1), ("R", "B", -1))


def selections(choices):
    out = []
    for (ident, color, x), choice in zip(TWO, choices):
        if choice == 0:
            continue
        if choice == 2:
            color = "B" if color == "R" else "R"
        if choice == 3:
            x = -x
        out.append((ident, color, x))
    return tuple(out)


def oracle_status(choices):
    if 0 in choices:
        return "coverage"
    return "pass" if choices == (1, 1) else "content"


choices = tuple(product(range(4), repeat=2))
cases = 0
for a, b in product(choices, repeat=2):
    modes = oracle_status(a), oracle_status(b)
    cross = ("skip" if "coverage" in modes else "same" if a == b else "different")
    require(status(audit(TWO, selections(a), beta(selections(b)))),
            (*modes, cross, modes == ("pass", "pass")), "case oracle")
    cases += 1

bad = [lambda: audit((), (), ()),
       lambda: normalize(((30, 0, "A"),), True),
       lambda: normalize((("A", "R", True),)),
       lambda: normalize(((10, 8, "C"),), True),
       lambda: normalize((("A", "R"),))]
for probe in bad:
    try:
        probe()
    except ValueError:
        continue
    raise RuntimeError("bad format not caught")

print(f"matrix={cases} conversions=14 invalid={len(bad)}")
