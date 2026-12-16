from fractions import Fraction

# Each tuple is (paper baseline, declared paper component, shared tally offset).
FIXTURE = {
    "baseline": (4, 0, 0),
    "main_clean": (4, 2, 0),
    "control_clean": (4, 0, 0),
    "main_shared": (4, 2, 1),
    "control_shared": (4, 0, 1),
    "main_unshared": (4, 2, 1),
    "control_unshared": (4, 0, 0),
}

def score(row):
    return None if row is None else sum(row)

def contrast(left, right):
    return None if left is None or right is None else left - right

def adjustment(main, control):
    return contrast(main, control)

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

b = score(FIXTURE["baseline"])
m = contrast(score(FIXTURE["main_shared"]), b)
n = contrast(score(FIXTURE["control_shared"]), b)
check("clean", [contrast(score(FIXTURE[k]), b) for k in ("main_clean", "control_clean")], [2, 0])
check("shared", [m, n], [3, 1])
check("shared-subtraction", adjustment(m, n), 2)
check("unshared-counterexample", adjustment(contrast(score(FIXTURE["main_unshared"]), b),
                                             contrast(score(FIXTURE["control_unshared"]), b)), 3)
check("missing-is-not-zero", adjustment(m, contrast(score(None), b)), None)
check("zero-is-defined", adjustment(m, 0), 3)
check("fixed-scale", Fraction(n, m), Fraction(1, 3))
check("same-total-different-stories", score((4, 3, 0)) == score((4, 2, 1)), True)
check("biased-control", contrast(score((4, 1, 0)), b), 1)
