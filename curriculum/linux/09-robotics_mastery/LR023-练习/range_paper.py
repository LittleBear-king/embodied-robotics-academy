"""Exact classroom range envelopes, no device calls or inputs other than --report."""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import json

B = 2
E = 1
MAX_GRID = 20


def require(ok, why):
    if not ok:
        raise ValueError(why)


def narrow(a,b):
    lo = max(x for x in (a[0],b[0]) if x is not None) if any(
        x is not None for x in (a[0],b[0])) else None
    hi = min(x for x in (a[1],b[1]) if x is not None) if any(
        x is not None for x in (a[1],b[1])) else None
    return None if lo is not None and hi is not None and lo>hi else (lo,hi)


def build(rows):
    groups = defaultdict(list)
    for group, status, obs in rows:
        if status != "missing":
            groups[group].append((status,obs))
    return groups


def analytical(rows):
    groups = build(rows)
    if not groups:
        return "unknown",None
    r = (0,None)
    for group in groups.values():
        c = (None,None)
        for kind, y in group:
            row = {"finite": (y-E,y+E), "above": (y-E,None),
                   "below": (None,y+E)}[kind]
            c = narrow(c,row)
            if c is None:
                return "contradiction",None
        span = tuple(None if x is None else x+dx for x,dx in zip(c,(-B,B)))
        r = narrow(r,span)
        if r is None:
            return "contradiction",None
    return "bounded_evidence",r


def witness(rows):
    groups = build(rows)
    if not groups:
        return None
    direct = []
    for r in range(MAX_GRID+1):
        ok = True
        for group in groups.values():
            suitable = False
            for b in range(-B,B+1):
                def row_possible(kind,y):
                    possible = [r+b+e for e in range(-E,E+1)]
                    return ((kind == "finite" and y in possible)
                            or (kind == "above" and any(z>=y for z in possible))
                            or (kind == "below" and any(z<=y for z in possible)))
                if all(row_possible(*row) for row in group):
                    suitable = True
                    break
            ok = ok and suitable
        if ok:
            direct.append(r)
    return direct


def compare(rows):
    state, span = analytical(rows)
    actual = witness(rows)
    if state == "unknown":
        expected = None
    elif state == "contradiction":
        expected = []
    else:
        lo,hi = span
        expected = list(range(lo,min(hi if hi is not None else MAX_GRID,MAX_GRID)+1))
    require(actual == expected, ("disagreement",rows,span))
    return [state,span]


def report():
    one = (("A","finite",10),)
    pair = one+(("A","finite",12),)
    specs = {
        "one":one,
        "pair":pair,
        "common_conflict":pair+(("A","finite",13),),
        "split_compatible":pair+(("B","finite",13),),
        "right_censored":(("A","above",12),),
        "left_censored":(("A","below",3),),
        "missing":(("A","missing",None),),
        "right_plus_finite":(("A","above",12),("A","finite",10)),
        "number_at_boundary":(("A","finite",12),),
    }
    states = {k:compare(v) for k,v in specs.items()}
    expect = {"one":(7,13),"pair":(9,13),"common_conflict":None,
              "split_compatible":(10,13),"right_censored":(9,None),
              "left_censored":(0,6),"missing":None,"right_plus_finite":(9,13),
              "number_at_boundary":(9,15)}
    require({k:v[1] for k,v in states.items()} == expect, "closed boundaries")
    require(states["common_conflict"][0] == "contradiction" and
            states["missing"][0] == "unknown", "evidence roles")
    objs = {"A":(8,9),"B":(13,14),"C":(14,15)}
    compat = {name:narrow(states["pair"][1],span) for name,span in objs.items()}
    require(compat == {"A":(9,9),"B":(13,13),"C":None}, "map ambiguity")
    events = [(kind,y) for kind,y in product(("finite","above","below"),range(9,15))]
    sweeps = 0
    for p,q in product(events,repeat=2):
        for same in ("A","B"):
            compare([("A",)+p,(same,)+q])
            sweeps += 1
    require(sweeps==648, "enumeration size")
    paths = [(b+u,b+v) for b,u,v in product((-2,2),(-1,1),(-1,1))]
    avg_var = sum(F(x+y,2)**2 for x,y in paths)/len(paths)
    diff_var = F(sum((y-x)**2 for x,y in paths),len(paths))
    require((avg_var,diff_var)==(F(9,2),2),"probability witnesses")
    points = [(3,4),(3,-4)]
    first = [x*x+y*y for x,y in points]
    new = [x*x+(y-2)**2 for x,y in points]
    require(first == [25,25] and new == [13,45],"geometric witness")
    return {"scenes":states,"map_intersections":compat,"sweeps":sweeps,
            "mean_error_var":avg_var,"difference_error_var":diff_var,
            "squared_ranges":[first,new]}


def main():
    p = ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__ == "__main__":
    main()
