"""Exact finite projection onto an artificial coupled integer domain."""
import argparse
import csv
from pathlib import Path

CASES = (
 ("interior", (1,2), "both", (1,2)),
 ("boundary", (3,3), "both", (3,3)),
 ("symmetric_over", (5,5), "both", (3,3)),
 ("asymmetric_over", (6,4), "both", (4,2)),
 ("already_boxed", (6,6), "both", (3,3)),
 ("tie", (4,3), "both", (3,3)),
 ("below_zero", (-2,2), "both", (0,2)),
 ("far_out", (10,4), "both", (6,0)),
 ("preserve_first", (5,5), "pin_x", (5,1)),
 ("no_pin_solution", (7,5), "pin_x", None),
 ("missing_coupling", (5,5), "unknown", None),
 ("single_bound_saturates", (7,0), "both", (6,0)),
)
DOMAIN = tuple((x,y) for x in range(7) for y in range(7) if x+y<=6)

def distance(a,b):
    return sum((u-v)**2 for u,v in zip(a,b))

def solve(p, rule):
    if rule=="unknown":
        return "unknown_domain", None, None, 0
    pool = [q for q in DOMAIN if rule!="pin_x" or q[0]==p[0]]
    if not pool:
        return "empty_domain", None, None, 0
    answer=min(pool,key=lambda q:(distance(q,p),q))
    cost=distance(answer,p)
    return ("unchanged" if answer==p else "projected",answer,cost,
            sum(distance(q,p)==cost for q in pool))

def analytic(p):
    # Independent structural reduction: for each x the best y is clipped
    # directly to the remaining cross-section; compare the seven minima.
    a,b=p
    pairs=[(x,max(0,min(6-x,b))) for x in range(7)]
    return min(pairs,key=lambda q:((q[0]-a)**2+(q[1]-b)**2,*q))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    rows=[]
    for name,p,rule,expected in CASES:
        status,q,cost,ties=solve(p,rule)
        if q!=expected:
            raise RuntimeError((name,q))
        box=tuple(max(0,min(6,v)) for v in p)
        feasible=("unknown" if rule=="unknown" else
                  "yes" if box in DOMAIN and (rule!="pin_x" or box[0]==p[0]) else "no")
        rows.append((name,*p,rule,*box,feasible,status,*(q or (None,None)),cost,ties))
    for a in range(-5,13):
        for b in range(-5,13):
            p=(a,b)
            q=solve(p,"both")[1]
            if q!=analytic(p) or solve(q,"both")[1]!=q:
                raise RuntimeError((p,q))
    if out:
        out.mkdir()
        for name,header,data in (
            ("decisions.csv","case,target_x,target_y,rule,box_x,box_y,box_feasible,status,result_x,result_y,squared_distance,minimizers",rows),
            ("domain.csv","x,y",DOMAIN),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n")
                w.writerow(header.split(","))
                w.writerows(data)
    print(f"{len(CASES)} cases; {len(DOMAIN)} feasible lattice points; 324 independent slice comparisons")
if __name__=="__main__":
    main()
