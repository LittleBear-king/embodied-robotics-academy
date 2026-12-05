import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

BOUNDS=((0,0),(1,1),(1,2),(2,3))

def decision(scope,id_ok,clock,age,domain,band,prior,review):
    lo,hi=band
    if not scope:
        return "outside_purpose",False,prior
    if not id_ok:
        reason="wrong_identity"
    elif not clock:
        reason="unknown_clock"
    elif age>2:
        reason="expired"
    elif not domain:
        reason="outside_domain"
    elif hi<-1 or lo>1:
        reason="contradiction"
    elif not (-1<=lo<=hi<=1):
        reason="interval_unknown"
    elif prior and not review:
        reason="needs_review"
    else:
        return "usable",True,False
    return reason,False,True

def report():
    rows=[]
    for s,i,k,a,d,b,p,r in product((False,True),(False,True),(False,True),(0,2,3),
                                     (False,True),BOUNDS,(False,True),(False,True)):
        why,use,next_hold=decision(s,i,k,a,d,b,p,r)
        rows.append(dict(scope=s,identity=i,clock=k,age=a,domain=d,band=list(b),
                         prior_hold=p,review=r,reason=why,use=use,next_hold=next_hold))
    return dict(version="Z098.paper.1",rows=rows,counts=dict(Counter(x["reason"] for x in rows)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
