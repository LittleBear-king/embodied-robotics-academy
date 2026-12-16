from fractions import Fraction
from itertools import product
from math import gcd


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def settlement(n, c, d):
    if type(n) is not int or type(c) is not int or type(d) is not int:
        return "bad_type", None
    if d <= 0:
        return "bad_denominator", None
    value = Fraction(2*n+c, d)
    category = "low" if value < -2 else "high" if value > 2 else "in"
    return category, (value.numerator, value.denominator)


def reference(n, c, d):
    if any(t.__class__ != int for t in (n, c, d)):
        return "bad_type", None
    if d < 1:
        return "bad_denominator", None
    signed = n+n+c
    if signed > 2*d:
        category = "high"
    elif signed < -2*d:
        category = "low"
    else:
        category = "in"
    divisor = next(k for k in range(d, 0, -1) if d % k == 0 and signed % k == 0)
    return category, (signed // divisor, d // divisor)


def violations(args, reply):
    want_category, want_value = reference(*args)
    category, value = reply
    if want_value is None:
        return () if reply == (want_category, None) else ("domain",)
    if value is None:
        return ("representation",)
    p, q = value
    if type(p) is not int or type(q) is not int or not q:
        return ("representation",)
    n, c, d = args
    return tuple(name for name, bad in (
        ("canonical", q < 0 or gcd(p, q) != 1),
        ("value", p*d != (n+n+c)*q),
        ("category", category != want_category),
    ) if bad)


def main():
    fixed = {
        (-3, 2, 2): ("in", (-2, 1)),
        (2, 2, 3): ("in", (2, 1)),
        (-3, 1, 2): ("low", (-5, 2)),
        (3, 1, 3): ("high", (7, 3)),
        (-1, 2, 9): ("in", (0, 1)),
        (1, 1, 2): ("in", (3, 2)),
    }
    for args, expected in fixed.items():
        check("hand-written witness", settlement(*args), expected)
        check("hand-written reference witness", reference(*args), expected)
    invalid = (((0,0,0), "bad_denominator"), ((1,1,-1), "bad_denominator"),
               ((1, "1", 1), "bad_type"), ((True,1,1), "bad_type"))
    for args, expected in invalid:
        check("invalid input", settlement(*args), (expected, None))
        check("independent invalid input", reference(*args), (expected, None))
    opposite = {"low": "high", "high": "low", "in": "in"}
    grid = tuple(product(range(-4,5), range(-4,5), range(1,7)))
    for n,c,d in grid:
        args = n,c,d
        reply = settlement(*args)
        check("independent exact arithmetic", reply, reference(*args))
        check("candidate fulfills contract", violations(args, reply), ())
        cat, (p,q) = reply
        check("sign symmetry", settlement(-n,-c,d), (opposite[cat],(-p,q)))
        check("scaled equality", settlement(2*n,2*c,2*d), reply)
        check("offset trade", settlement(n+1,c-2,d), reply)
    neg = (
        ((2,2,3), ("high",(2,1)), ("category",)),
        ((-3,1,2), ("high",(5,2)), ("value","category")),
        ((1,1,2), ("in",(1,1)), ("value",)),
        ((2,2,3), ("in",(6,3)), ("canonical",)),
        ((0,0,0), ("in",(0,1)), ("domain",)),
        ((1,1,2), ("in",(0,0)), ("representation",)),
    )
    for args, bad_reply, why in neg:
        check("deliberate variant is refused for right reason", violations(args,bad_reply), why)
    check("grid size", len(set(grid)), 486)
    print("HM040 offline paper-ledger independent acceptance PASS")
    print(f"fixed={len(fixed)} invalid={len(invalid)} grid={len(grid)} properties={3*len(grid)}")
    print(f"deliberately defective replies refused with exact reasons={len(neg)}")


if __name__ == "__main__":
    main()
