from fractions import Fraction

# name -> (one-off paper effort, retrieval ticks, reconciliation ticks, hard-gate)
DESIGNS = {
    "one-book": (20,8,6,True),
    "index": (25,6,4,True),
    "zones": (32,5,3,True),
    "copy-heavy": (28,7,5,True),
    "no-id": (8,4,2,False),
    "unwitnessed": (10,3,1,None),
}

def front(designs):
    passed = {k:v[:3] for k,v in designs.items() if v[3] is True}
    return sorted(k for k,a in passed.items() if not any(
        other != k and all(x <= y for x,y in zip(b,a,strict=True))
        and any(x < y for x,y in zip(b,a,strict=True))
        for other,b in passed.items()))

def score(alt, weight):
    one_off, retrieval, _, valid = DESIGNS[alt]
    if valid is not True:
        raise ValueError("not eligible for trade-off")
    return one_off + weight*retrieval

def winners(choices,w):
    values = {a:score(a,w) for a in choices}
    m = min(values.values())
    return sorted(a for a,v in values.items() if v==m)

def max_regret(choices,a,left,right):
    # For fixed a, regret is the maximum of affine differences.
    return max(score(a,w)-min(score(b,w) for b in choices) for w in (left,right))

def check(label,got,wanted):
    if got != wanted:
        raise AssertionError(f"{label}: {got!r} != {wanted!r}")
    print(f"{label}: {got}")

def run():
    choices = front(DESIGNS)
    check("feasible nondominated choices",choices,["index","one-book","zones"])
    check("ordering of candidate descriptions immaterial",
          front(dict(reversed(list(DESIGNS.items())))),choices)
    check("low retrieval weight",winners(choices,Fraction(1)),["one-book"])
    check("first exact breakpoint",winners(choices,Fraction(5,2)),["index","one-book"])
    check("interior interval",winners(choices,Fraction(4)),["index"])
    check("second exact breakpoint",winners(choices,Fraction(7)),["index","zones"])
    check("large retrieval weight",winners(choices,Fraction(8)),["zones"])
    regrets = {a:max_regret(choices,a,1,8) for a in choices}
    check("robust regret across weight interval",regrets,{"index":3,"one-book":12,"zones":9})
    expanded = [a for a,v in DESIGNS.items() if v[3] is True]
    check("dominated alternative never needed on grid",
          [winners(choices,Fraction(k,4)) for k in range(33)],
          [winners(expanded,Fraction(k,4)) for k in range(33)])
    mutated = dict(DESIGNS, index=(25,6,4,None))
    check("missing witness cannot be traded off",front(mutated),["copy-heavy","one-book","zones"])
    try:
        score("no-id",0)
    except ValueError as exc:
        check("infeasible alternative excluded before weights",str(exc),"not eligible for trade-off")
    else:
        raise AssertionError("allowed infeasible weighted score")

if __name__ == "__main__":
    run()
