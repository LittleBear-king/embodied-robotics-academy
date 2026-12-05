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
    rep=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(rep)=={"version","counts","rows"} and rep["version"]=="Z094.paper.1","root")
    need(len(rep["rows"])==576,"length")
    hand=dict(not_observation=384,wrong_clock=96,wrong_identity=48,wrong_version=24,
              A=4,B=8,ambiguous=8,outside=4)
    need(rep["counts"]==hand,"hand counts")
    windows={"A":set(range(4)),"B":set(range(4,8))}
    counts=Counter()
    zeros=0
    anchors=[]
    for j,(r,c,i,v,k,t,n) in enumerate(product(
          ((1,1),(4,4),(3,4),(7,8),(-1,-1),(6,7)),(False,True),(False,True),(False,True),
          ("observation","note","historical_intent"),(9,12),(0,2))):
        row=rep["rows"][j]
        need(all(type(row[field]) is bool for field in ("clock","identity","version")),f"row {j} types")
        g=set(range(r[0],r[1]+1))
        matching=[name for name,s in windows.items() if g<=s]
        verdict=matching[0] if len(matching)==1 else (
            "ambiguous" if any(g&s for s in windows.values()) else "outside")
        masks=(k!="observation",not c,not i,not v,True)
        reason=("not_observation","wrong_clock","wrong_identity","wrong_version",verdict)[masks.index(True)]
        window=reason if reason in windows else None
        known=n if window is not None else None
        expected=dict(effective=list(r),clock=c,identity=i,version=v,kind=k,arrival=t,value=n,
                      reason=reason,window=window,published=known)
        need(row==expected,f"row {j} differs")
        counts[reason]+=1
        zeros+=known==0
        if c and i and v and k=="observation" and t==9 and n==0:
            anchors.append(reason)
    need(dict(counts)==rep["counts"] and zeros==6,"all rows and zeros")
    need(anchors==["A","B","ambiguous","ambiguous","outside","B"],"hand windows")
    print("Z094: 576 independent set/mask trials, 12 published including 6 zeros")

if __name__=="__main__":
    main()
