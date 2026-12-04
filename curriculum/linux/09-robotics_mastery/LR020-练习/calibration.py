"""LR020: no inputs except the report flag, exact rational synthetic exercise."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json

ROWS = ((0, 1, F(1)), (0, 3, F(1, 4)), (2, 5, F(1)))
EPS = F(1, 2)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def audit(b, s, reference=F(9)):
    r = [b + x*s - y for x, y, _ in ROWS]
    obj = sum(w*d*d for d, (_, _, w) in zip(r, ROWS))
    margin = 3 - b - s
    err = None if reference is None else b+4*s-reference
    valid = None if err is None else abs(err) <= EPS
    return {"parameters": [b, s], "objective": obj, "signed_train": r,
            "gate_margin": margin, "hard_ok": min(b, s, margin) >= 0,
            "hold_error": err, "hold_ok": valid}


def closed_form():
    u0 = sum(y*w for x, y, w in ROWS if x == 0) / sum(
        w for x, _, w in ROWS if x == 0)
    v0 = F(5)
    q = sum(w for x, _, w in ROWS if x == 0)
    u1 = (q*u0 + (6-v0))/(q+1)
    v1 = 6-u1
    g = (2*q*(u1-u0), 2*(v1-v0))
    require(g[0] == g[1] < 0 and v1 >= u1 >= 0, "certificate")
    return ((u0, (v0-u0)/2), (u1, (v1-u1)/2), g)


def grid():
    d = 90
    best = None
    ties = []
    count = 0
    for i in range(3*d+1):
        for j in range(3*d-i+1):
            score = 4*(i-d)**2+(i-3*d)**2+4*(i+2*j-5*d)**2
            count += 1
            if best is None or score < best:
                best = score
                ties = [(i, j)]
            elif score == best:
                ties.append((i, j))
    return [(F(i,d), F(j,d)) for i,j in ties], F(best,4*d*d), count


def counterexamples():
    def values(x):
        a = 1+2*x
        k = F(1, 2)
        return [a, a+k*x*(x-2)*(x-4), a+k*x*(x-1)*(x-2)*(x-4)]
    out = {x:values(x) for x in range(5)}
    require(all(len(set(out[x])) == 1 for x in (0, 2, 4)), "fixed rows")
    require(out[1] == [3, F(9,2), 3] and out[3] == [7, F(11,2), 4],
            "uncovered witnesses")
    return out


def report():
    unbounded, constrained, grad = closed_form()
    table = {"unweighted": audit(F(2), F(3,2)),
             "weighted": audit(*unbounded), "hard": audit(*constrained)}
    winners, objective, cells = grid()
    require(unbounded == (F(7,5),F(9,5)), "unconstrained solution")
    require(winners == [constrained] == [(F(11,9),F(16,9))], "independent enumeration")
    require(cells == 36856 and objective == table["hard"]["objective"] == F(8,9),
            "enumeration scope or objective")
    require(table["weighted"]["objective"] == F(4,5) and grad == (F(-4,9),)*2,
            "unbounded objective or certificate gradient")
    pairs = [(row["hard_ok"], row["hold_ok"]) for row in table.values()]
    require(pairs == [(False,False),(False,True),(True,False)], "different decisions")
    require(audit(F(1),F(2))["objective"] == 1 and
            audit(F(1),F(2))["hold_ok"], "not infeasible")
    require(audit(*constrained, reference=None)["hold_ok"] is None,
            "missing reference")
    pred = constrained[0]+4*constrained[1]
    require(audit(*constrained, reference=pred+EPS)["hold_ok"], "inclusive bound")
    require(not audit(*constrained, reference=pred+EPS+F(1,1000))["hold_ok"],
            "beyond bound")
    new_b = (F(1)+F(4,4))/(1+F(1,4))
    new_s = (5-new_b)/2
    changes = [new_b+x*new_s-(unbounded[0]+x*unbounded[1]) for x in (0,2,4)]
    require(changes == [F(1,5),0,F(-1,5)], "B perturbation")
    # Encode x'=2*x: the wrong gate can accept the rejected point.
    b, s = unbounded
    require(b+s/2 <= 3 < b+2*(s/2), "transformed contract")
    return {"table": table, "continuum_gradient": grad, "enumerated": cells,
            "counterexamples": counterexamples(), "B_plus_one": changes,
            "missing_hold": None, "all_decisions": "no_release"}


def main():
    parser = ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(report(), sort_keys=True, default=str, separators=(",", ":")))


if __name__ == "__main__":
    main()
