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
    need(set(d)=={"version","counts","rows"} and d["version"]=="Z095.paper.1","root")
    need(len(d["rows"])==480,"length")
    hand=dict(physical_source_absent=240,wrong_identity=120,wrong_method=60,
              wrong_epoch=30,no_independent_reference=15,contradicted=3,outside=3,
              partial=4,supported=4,unknown=1)
    need(d["counts"]==hand,"hand counts")
    counts=Counter()
    matrix={}
    permitted={-1,0,1}
    for n,(q,use,i,m,t,a,b) in enumerate(product(
        ("A","AB","BC","CD","ABCD"),("paper","physical"),*([(False,True)]*4),
        ((-1,0),(1,2),(2,3)))):
        r=d["rows"][n]
        need(all(type(r[field]) is bool for field in ("identity","method","epoch","independent")),f"row {n} types")
        offered={"A":[0,1],"B":list(b)}
        gates=(use=="physical",not i,not m,not t,not a)
        blockers=("physical_source_absent","wrong_identity","wrong_method","wrong_epoch","no_independent_reference")
        scope=[]
        missing=[]
        contrary=[]
        if any(gates):
            state=blockers[gates.index(True)]
        else:
            allowed=[]
            for key in "ABCD":
                if key not in q:
                    continue
                if key not in offered:
                    missing.append(key)
                    continue
                scope.append(key)
                lo,hi=offered[key]
                # The integer grid is exact for these fixed integer endpoint predicates.
                points=set(range(lo,hi+1))
                if points<=permitted:
                    allowed.append(key)
                if not points&permitted:
                    contrary.append(key)
            possibilities=(bool(contrary),not scope,bool(missing),len(allowed)==len(q),True)
            state=("contradicted","outside","partial","supported","unknown")[possibilities.index(True)]
            matrix.setdefault(q,[]).append(state)
        need(r==dict(task=q,use=use,identity=i,method=m,epoch=t,independent=a,
                     offered=offered,status=state,admissible=scope,
                     missing_in_admissible_scope=missing,contrary=contrary),f"row {n} differs")
        counts[state]+=1
    need(dict(counts)==hand,"independent counts")
    need(matrix=={"A":["supported"]*3,"AB":["supported","unknown","contradicted"],
                  "BC":["partial","partial","contradicted"],"CD":["outside"]*3,
                  "ABCD":["partial","partial","contradicted"]},"hand matrix")
    print("Z095: 480 independent point/interval/mask cases; 240 physical-source rejects; 15 paper gates")

if __name__=="__main__":
    main()
