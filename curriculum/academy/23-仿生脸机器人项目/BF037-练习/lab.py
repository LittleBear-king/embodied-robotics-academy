"""Paper targets and fictional observations; no motion or device endpoints."""
import argparse
import csv
from pathlib import Path

WINDOW=(-4,5)
TICKS=(1,2,3,4)
# Each observation is (tick, position, source).
CASES={
 "normal":(3,((1,2,"current"),(2,3,"current"),(3,3,"current"),(4,3,"current"))),
 "clip-high":(8,((1,3,"current"),(2,5,"current"),(3,5,"current"),(4,5,"current"))),
 "clip-low":(-7,((1,-2,"current"),(2,-3,"current"),(3,-4,"current"),(4,-4,"current"))),
 "edge":(5,((1,4,"current"),(2,5,"current"),(3,5,"current"),(4,5,"current"))),
 "not-reached":(8,((1,3,"current"),(2,4,"current"),(3,3,"current"),(4,4,"current"))),
 "gap":(8,((1,3,"current"),(2,5,"current"),(4,5,"current"))),
 "echo":(8,((1,3,"current"),(2,5,"echo"),(3,5,"echo"),(4,5,"echo"))),
 "old":(8,((1,3,"current"),(2,5,"old"),(3,5,"old"),(4,5,"old"))),
 "later":(8,((1,3,"current"),(2,4,"current"),(3,4,"current"),(4,5,"current"),(5,5,"current"))),
 "relapse":(8,((1,5,"current"),(2,5,"current"),(3,4,"current"),(4,4,"current"))),
 "conflict":(8,((1,4,"current"),(2,4,"current"),(3,5,"current"),(4,5,"current"),(4,4,"current"))),
}

def judge(raw,records):
    lo,hi=WINDOW
    target=max(lo,min(hi,raw))
    seen={}
    for t,value,source in records:
        if source=="current" and t in TICKS:
            seen.setdefault(t,set()).add(value)
    exact={t:next(iter(values)) for t,values in seen.items() if len(values)==1}
    yes=[t for t in TICKS[1:] if exact.get(t-1)==target==exact.get(t)]
    tail=exact.get(4)
    state=("arrived" if 4 in yes else "unknown" if len(exact)!=len(TICKS) else "not-settled")
    return (target,target-raw,"yes" if target!=raw else "no",yes[0] if yes else None,
            tail,tail-target if tail is not None else None,tail-raw if tail is not None else None,state,0)

def export(path):
    path.mkdir(exist_ok=False)
    for name,header,rows in (
        ("observations",("case","tick","value","source"),
         ((case,*r) for case,(_,data) in CASES.items() for r in data)),
        ("summary",("case","requested","effective","clip_delta","clipped","first_pair_end","tail",
         "effective_error","requested_error","state","effects"),
         ((case,raw,*judge(raw,records)) for case,(raw,records) in CASES.items())),
    ):
        with (path/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF037: 11 symbolic reports, no physical targets or observations.")
