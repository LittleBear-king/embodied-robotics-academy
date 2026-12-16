from fractions import Fraction as F
from itertools import combinations

FAULTS = ("strict", "absolute", "floor", "raw", "swap")
ALL = frozenset(FAULTS)
PAGES = {
    "A": (-2,2), "B": (3,2), "C": (-4,3), "D": (2,2), "E": (0,1)
}
TABLE = {
    "A": frozenset(("strict","absolute","raw")),
    "B": frozenset(("floor","swap")),
    "C": frozenset(("absolute","floor","swap")),
    "D": frozenset(("strict","raw")),
    "E": frozenset(),
}


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def evaluate(n,d,mode=None,l=F(-1),u=F(1)):
    if not isinstance(n,int) or not isinstance(d,int) or d <= 0 or l > u:
        raise ValueError("paper input outside domain")
    val = F(abs(n) if mode == "absolute" else n,d)
    if mode == "floor":
        val = F(val.numerator // val.denominator)
    category = "low" if val < l else "high" if val > u else "in"
    if mode == "strict":
        if val <= l:
            category = "low"
        elif val >= u:
            category = "high"
    if mode == "swap":
        category = {"low":"high","high":"low","in":"in"}[category]
    pair = (n,d) if mode == "raw" else (val.numerator,val.denominator)
    return pair,category


def coverage(matrix, labels):
    return frozenset().union(*(matrix[i] for i in labels))


def enumerate_best(matrix, universe, copies=1):
    for n in range(len(matrix)+1):
        choices = tuple(keys for keys in combinations(matrix,n)
                        if all(sum(f in matrix[k] for k in keys) >= copies for f in universe))
        if choices:
            return choices
    return ()


def dp_size(matrix, universe):
    bits = {f: 1<<i for i,f in enumerate(sorted(universe))}
    full = sum(bits.values())
    minima = {0:0}
    for row in matrix.values():
        mask = sum(bits[f] for f in row if f in bits)
        nxt = dict(minima)
        for old,n in minima.items():
            expanded = old | mask
            nxt[expanded] = min(nxt.get(expanded,n+1),n+1)
        minima = nxt
    return minima.get(full)


def greedy(matrix, universe):
    uncovered = set(universe)
    chosen = []
    while uncovered:
        p = max(matrix,key=lambda k: len(uncovered & matrix[k]))
        hit = uncovered & matrix[p]
        if not hit:
            return ()
        chosen.append(p)
        uncovered -= hit
    return tuple(chosen)


def main():
    matrix = {p:frozenset(f for f in FAULTS if evaluate(*args,f)!=evaluate(*args))
              for p,args in PAGES.items()}
    check("independently hand-written table", matrix, TABLE)
    check("precise signed/canonical fixture", evaluate(*PAGES["A"]), ((-1,1),"in"))
    check("normal outside report is correct", evaluate(*PAGES["B"]), ((3,2),"high"))
    check("classification-only masks floor at C", evaluate(*PAGES["C"],"floor")[1],
          evaluate(*PAGES["C"])[1])
    check("value-only masks strict boundary at A", evaluate(*PAGES["A"],"strict")[0],
          evaluate(*PAGES["A"])[0])
    check("C full output detects floor", "floor" in matrix["C"], True)
    check("A full output detects strict", "strict" in matrix["A"], True)
    check("all minimum sets", enumerate_best(matrix,ALL),(("A","B"),("A","C"),("C","D")))
    check("independent DP minimum", dp_size(matrix,ALL), 2)
    check("two witnesses per fault", enumerate_best(matrix,ALL,2),(("A","B","C","D"),))
    check("sub-library A/B feasible",coverage(matrix,"AB"),ALL)
    check("sub-library D/B misses exactly sign", ALL-coverage(matrix,"DB"),{"absolute"})
    example = {"large":{1,2,3,4}, "midA":{1,2,5}, "midB":{3,4,6}}
    check("greedy counterexample", greedy(example,set(range(1,7))), ("large","midA","midB"))
    check("exact better pair", enumerate_best(example,set(range(1,7))), (("midA","midB"),))
    check("independent exact size", dp_size(example,set(range(1,7))),2)
    check("empty family needs empty set", enumerate_best(matrix,set()),((),))
    check("nonempty unreachable family", enumerate_best(matrix,{"unseen"}),())
    try:
        evaluate(0,0)
    except ValueError as exc:
        check("fixed invalid input", str(exc), "paper input outside domain")
    else:
        raise ValueError("bad paper denominator accepted")
    print("HM050 offline minimum paper-test library PASS")
    print("paper pages=5; defect columns=5; candidate subsets=32; minimum size=2")
    print("minimum AB AC CD; two-witness ABCD; independent DP and greedy counterexample PASS")


if __name__ == "__main__":
    main()
