from collections import Counter
from fractions import Fraction as F
from itertools import product

BASE = (("A", "a1", 2, 2), ("A", "a2", 4, 2), ("B", "b1", 8, 1))

def totals(rows, k):
    result = {u: Counter(A=0, B=0) for u in ("episode", "step", "tick", "window")}
    for robot, ep, size, dt in rows:
        for u, n in zip(result, (1, size, size*dt, max(0, size-k+1))):
            result[u][robot] += n
    return result

def witness(rows, k):
    pages = [{("e", name, 0) for r, name, n, d in rows if r == robot}
             for robot in "AB"]
    steps = [{(name, i) for r, name, n, d in rows if r == robot for i in range(n)}
             for robot in "AB"]
    ticks = [{(name, t) for r, name, n, d in rows if r == robot
              for i in range(n) for t in range(i*d, (i+1)*d)} for robot in "AB"]
    windows = [{(name, start) for name, start in seats
                if all((name, start+j) in seats for j in range(k))}
               for seats in steps]
    return dict(zip(("episode", "step", "tick", "window"),
                    [Counter(A=len(a), B=len(b)) for a, b in (pages, steps, ticks, windows)]))

def shares(counts):
    n = sum(counts.values())
    return None if n == 0 else tuple(F(counts[r], n) for r in "AB")

def require(condition, reason):
    if not condition:
        raise SystemExit(reason)

def main():
    result = totals(BASE, 3)
    expected = ((F(2,3), F(1,3)), (F(3,7), F(4,7)),
                (F(3,5), F(2,5)), (F(1,4), F(3,4)))
    require(tuple(map(shares, result.values())) == expected, "paper anchors")
    dedup = dict.fromkeys(BASE + (BASE[0],))
    require(totals(tuple(dedup), 3) == result, "republish not new evidence")
    require(shares(totals(BASE, 9)["window"]) is None, "empty window pool")
    trials = 0
    for n1, n2, n3, d1, d2, d3, k in product(range(1,6), range(1,6), range(1,6),
                                                   range(1,4), range(1,4), range(1,4), range(1,8)):
        rows = (("A","a1",n1,d1), ("A","a2",n2,d2), ("B","b1",n3,d3))
        require(totals(rows,k) == witness(rows,k), f"witness mismatch {rows} {k}")
        trials += 1
    detail = tuple(F(1,2)*F(1,2)*F(1,n) for n in (2,4)) + (F(1,2)*F(1,8),)
    require(detail == (F(1,8), F(1,16), F(1,16)), "hierarchy expected")
    step_a = sum(detail[i]*n for i,n in enumerate((2,4)))
    require(step_a == F(1,2) and all(shares(result["step"])[0] != x for x in (step_a,F(2,3))), "distinct measures")
    target = (F(1,8), F(1,16), F(1,16))
    ratio = tuple(q/(F(1,14)) for q in target)
    require(sum(w*n*F(1,14) for w,n in zip(ratio,(2,4,8))) == 1, "weight normalization")
    require(ratio == (F(7,4), F(7,8), F(7,8)), "ratio anchors")
    p_seen_a1 = 1 - (1-F(1,4))**4
    require(p_seen_a1 == F(175,256),"presence anchor")
    for u, (a,b) in zip(result,expected):
        print(f"{u} A={result[u]['A']} B={result[u]['B']} shares={a},{b}")
    print("hierarchy per step a1,a2,b1 =", *detail)
    print("importance ratios =", *ratio, "4 draws a1 included =", p_seen_a1)
    print("cross-check =",trials,"finite ledgers; empty windows = undefined")
if __name__ == "__main__":
    main()
