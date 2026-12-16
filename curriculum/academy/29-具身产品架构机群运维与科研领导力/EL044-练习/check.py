from fractions import Fraction

ROWS = {
    "amber": (("a", 3, 0), ("b", 3, 0), ("c", 3, 0), ("d", 3, 4)),
    "jade": (("a", 2, 1), ("b", 2, 1), ("c", 2, 1), ("d", 2, 1)),
    "paper": (("a", 3, 0), ("b", 3, 0), ("c", 3, 0), ("d", 3, None)),
}

def score(rows):
    if {k for k, _, _ in rows} != set("abcd") or len(rows) != 4:
        raise ValueError("card scope does not match")
    if any(not 0 <= x <= 3 or y is not None and not 0 <= y <= 4 for _, x, y in rows):
        raise ValueError("value outside fixture")
    mark = sum(x for _, x, _ in rows)
    known = sum(y for _, _, y in rows if y is not None)
    unknown = sum(y is None for _, _, y in rows)
    return Fraction(mark, 12), (known, known + unknown * 4)

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("amber", score(ROWS["amber"]), (Fraction(1), (4, 4)))
check("jade", score(ROWS["jade"]), (Fraction(2, 3), (4, 4)))
check("paper", score(ROWS["paper"]), (Fraction(1), (0, 4)))
check("more concentrated", max(y for _, _, y in ROWS["amber"]), 4)
check("less concentrated", max(y for _, _, y in ROWS["jade"]), 1)
check("permutation invariant", score(ROWS["amber"][::-1]), score(ROWS["amber"]))
for wrong in (ROWS["amber"][:-1], ROWS["amber"][:-1] + (ROWS["amber"][0],),
              ROWS["amber"][:-1] + (("d", 3, 5),)):
    try:
        score(wrong)
    except ValueError:
        print("invalid fixture rejected")
    else:
        raise RuntimeError("invalid fixture accepted")
