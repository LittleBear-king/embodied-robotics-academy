"""Exact fictional bilateral calibration, no hardware or exported commands."""
import argparse
import csv
from fractions import Fraction as Q
from pathlib import Path

# Registry: (zero, slope) in a common bilateral semantic coordinate.
AFFINE={"L":(Q(1),Q(2)),"R":(Q(-1),Q(1))}
ANCHORS={"L":((-1,-1),(1,3)),"R":((-1,-2),(1,0))}

def estimate(points):
    (x0,y0),(x1,y1)=points
    slope=Q(y1-y0,x1-x0)
    return y0-slope*x0,slope

CAL={side:estimate(points) for side,points in ANCHORS.items()}
TARGETS=(Q(-3),Q(-1),Q(0),Q(1),Q(3),Q(5))
POLICIES=("shared","offset-only","slope-only","separate","missing-side","wrong-version")

def observation(side,u):
    b,s=AFFINE[side]
    return b+s*u

def trials():
    for policy in POLICIES:
        for q in TARGETS:
            if policy=="shared":
                given={"L":q,"R":q}
            elif policy=="offset-only":
                given={side:q-b for side,(b,s) in CAL.items()}
            elif policy=="slope-only":
                given={side:q/s for side,(b,s) in CAL.items()}
            else:
                given={side:(q-b)/s for side,(b,s) in CAL.items()}
            values={side:observation(side,x) if -4<=x<=4 else None for side,x in given.items()}
            if policy=="wrong-version":
                values={}
            if policy=="missing-side":
                values["R"]=None
            l,r=values.get("L"),values.get("R")
            valid=l is not None and r is not None
            state=("paired" if valid else "wrong-version" if policy=="wrong-version" else
                   "outside-toy-range" if any(not -4<=x<=4 for x in given.values()) else "missing-side")
            yield (policy,q,l,r,l-r if valid else None,(l+r)/2-q if valid else None,state,0)

def export(d):
    d.mkdir(exist_ok=False)
    with (d/"anchors.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("side","input","response"))
        w.writerows((side,*point) for side,points in ANCHORS.items() for point in points)
    with (d/"pairs.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("policy","target","left","right","symmetry","common_error","state","effects"))
        w.writerows(trials())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF035: 36 hypothetical pairs, no hardware.")
