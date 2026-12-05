import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","rows"} and d["version"]=="Z097.paper.1","root")
    need(len(d["rows"])==252,"length")
    hand=dict(conflict=54,already=60,no_guarantee=46,query=92)
    need(d["counts"]==hand,"hand counts")
    anchors={}
    counts=Counter()
    for n,(x0,y0,budget,r,goal) in enumerate(product(
            (0,1),range(7),range(3),(0,1),("pair","slope","offset"))):
        row=d["rows"][n]
        need(all(type(z) is int for z in row["input"][:4]),f"row {n} types")
        H=sorted((y0-x0*g,g) for g in range(4) if 0<=y0-x0*g<=3)
        def labels(ws):
            if goal=="pair":
                return sorted({f"{b}:{g}" for b,g in ws})
            return sorted({str(w[int(goal=="slope")]) for w in ws})
        base=len(labels(H))
        variants=[]
        for xx in [-1,0,1,2]:
            cost=abs(xx) if xx>=0 else 2
            if cost>budget:
                continue
            branches=[]
            # Global bound: all nominal b+g*x in [-3,9]; at most one unit of error.
            for obs in range(-4,11):
                children=[(b,g) for b,g in H if abs(obs-b-g*xx)<=r]
                if children:
                    branches.append([obs,labels(children)])
            variants.append(dict(x=xx,cost=cost,branches=branches,
                                 worst=max([len(vals) for _,vals in branches]+[0])))
        options=[q for q in variants if q["worst"]<base]
        picks=[]
        if not base:
            state="conflict"
        elif base==1:
            state="already"
        elif not options:
            state="no_guarantee"
        else:
            state="query"
            low=min(q["worst"] for q in options)
            survivors=[q for q in options if q["worst"]==low]
            cheaper=min(q["cost"] for q in survivors)
            picks=[q["x"] for q in survivors if q["cost"]==cheaper]
        need(row==dict(input=[x0,y0,budget,r,goal],worlds=list(map(list,H)),
                       baseline=base,trials=variants,state=state,picks=picks),f"row {n} differs")
        counts[state]+=1
        anchors[(x0,y0,budget,r,goal)]=(state,picks,[q["worst"] for q in variants])
    need(dict(counts)==hand,"independent counts")
    need(anchors[(1,3,2,1,"pair")]==("query",[-1],[2,3,4,3]),"large budget anchor")
    need(anchors[(1,3,0,1,"pair")]==("query",[0],[3]),"small budget anchor")
    need(anchors[(1,1,2,1,"pair")]==("no_guarantee",[],[2,2,2,2]),"touch anchor")
    need(anchors[(0,2,2,1,"offset")][0]=="already","offset anchor")
    need(anchors[(0,6,2,1,"pair")][0]=="conflict","conflict anchor")
    print("Z097: 252 independent backward compatibility/goal-set rows; five hand anchors verified")

if __name__=="__main__":
    main()
