"""Fictional paired loss indices; not a hardware safety decision or control tool."""
import argparse
import csv
from pathlib import Path

# Each pair is a dimensionless interval. None means no witness.
CARDS = {
    "frame-sparse": ("frame", (4,6), (0,1), (1,2), (0,1), True, False, False, True),
    "frame-contained": ("frame",(4,6),(0,1),(1,2),(0,1),True,True,True,True),
    "neck-contained": ("neck",(1,2),(0,1),(1,2),(8,9),True,True,True,True),
    "neck-missing-load": ("neck",(1,2),(0,1),(1,2),None,True,True,True,True),
    "skin-conflict": ("skin",(7,9),(0,1),(1,2),(5,6),True,True,True,True),
    "skin-old-witness": ("skin",(7,9),(0,1),(1,2),(5,6),False,True,True,True),
    "skin-overlap": ("skin",(2,5),(1,3),(3,6),(1,3),True,True,True,True),
    "tie": ("frame",(2,3),(1,2),(2,3),(1,2),True,True,True,True),
    "skin-needs-independent-stop": ("skin",(7,9),(0,1),(1,2),(5,6),True,True,False,True),
    "neck-needs-observer": ("neck",(1,2),(0,1),(1,2),(8,9),True,True,True,False),
}


def profile(axes):
    return all(x is not None for x in axes)


def strict(a,b):
    return all(x==y or x[1]<=y[0] for x,y in zip(a,b)) and any(x[1]<y[0] for x,y in zip(a,b))


def compare(hold, release, applicable):
    if not applicable or not profile(hold) or not profile(release):
        return "unknown"
    if hold == release:
        return "same-bounds"
    if strict(hold,release):
        return "hold-paper-lower"
    if strict(release,hold):
        return "release-paper-lower"
    if any(x[1] < y[0] for x,y in zip(hold,release)) and any(y[1] < x[0] for x,y in zip(hold,release)):
        return "tradeoff"
    return "overlap-not-ordered"


def export(path):
    path.mkdir(exist_ok=False)
    def txt(i):
        return "" if i is None else f"{i[0]}:{i[1]}"
    rows=[]
    for key,(target,ha,hb,ra,rb,current,contained,stop,independent_obs) in CARDS.items():
        tag=compare((ha,hb),(ra,rb),current)
        gaps = "+".join(label for label,ok in (
            ("applicability",current),("profiles",profile((ha,hb,ra,rb))),
            ("containment",contained),("independent-stop",stop),("independent-observation",independent_obs)) if not ok)
        rows.append((key,target,*map(txt,(ha,hb,ra,rb)),*map(int,(current,contained,stop,independent_obs)),
                     tag,gaps,"blocked-review" if gaps else "review-only",0))
    with (path/"cards.csv").open("x",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("card","object","hold-local","hold-displacement","release-local","release-displacement",
                    "current","contained","independent_stop","independent_observation","comparison","missing","paper_status","effects"))
        w.writerows(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    args=p.parse_args()
    if args.new_dir:
        export(args.new_dir)
    print("BF027: ten fictional cards; no action or hardware.")
