import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

COST=((-1,2),(0,0),(1,1),(2,2))

def tag(pair,goal):
    b,g=pair
    return f"{b}:{g}" if goal=="pair" else str(g if goal=="slope" else b)

def record(x0,y0,budget,r,goal):
    worlds=[p for p in product(range(4),repeat=2) if p[0]+p[1]*x0==y0]
    baseline=len({tag(p,goal) for p in worlds})
    trials=[]
    for x,cost in COST:
        if cost>budget:
            continue
        groups={}
        for b,g in worlds:
            for error in range(-r,r+1):
                groups.setdefault(b+g*x+error,set()).add(tag((b,g),goal))
        rows=[[z,sorted(groups[z])] for z in sorted(groups)]
        trials.append(dict(x=x,cost=cost,worst=max((len(v) for _,v in rows),default=0),branches=rows))
    picks=[]
    if baseline==0:
        state="conflict"
    elif baseline==1:
        state="already"
    else:
        best=min((t["worst"],t["cost"]) for t in trials)
        if best[0]>=baseline:
            state="no_guarantee"
        else:
            state="query"
            picks=[t["x"] for t in trials if (t["worst"],t["cost"])==best]
    return dict(input=[x0,y0,budget,r,goal],worlds=list(map(list,worlds)),
                baseline=baseline,trials=trials,state=state,picks=picks)

def report():
    rows=[record(*args) for args in product((0,1),range(7),range(3),(0,1),("pair","slope","offset"))]
    return dict(version="Z097.paper.1",rows=rows,counts=dict(Counter(r["state"] for r in rows)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
