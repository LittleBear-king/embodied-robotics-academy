import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

RANGES=((1,1),(4,4),(3,4),(7,8),(-1,-1),(6,7))

def explain(bounds,clock,identity,version,kind,value):
    window=None
    if kind!="observation":
        state="not_observation"
    elif not clock:
        state="wrong_clock"
    elif not identity:
        state="wrong_identity"
    elif not version:
        state="wrong_version"
    else:
        lo,hi=bounds
        if 0<=lo<=hi<4:
            state,window="A","A"
        elif 4<=lo<=hi<8:
            state,window="B","B"
        elif hi<0 or lo>=8:
            state="outside"
        else:
            state="ambiguous"
    return dict(reason=state,window=window,published=value if window is not None else None)

def report():
    rows=[]
    for r,c,i,v,k,t,n in product(RANGES,(False,True),(False,True),(False,True),
          ("observation","note","historical_intent"),(9,12),(0,2)):
        result=explain(r,c,i,v,k,n)
        rows.append(dict(effective=list(r),clock=c,identity=i,version=v,kind=k,
                         arrival=t,value=n,**result))
    return dict(version="Z094.paper.1",rows=rows,counts=dict(Counter(r["reason"] for r in rows)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
