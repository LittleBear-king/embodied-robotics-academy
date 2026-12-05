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
    need(set(d)=={"version","counts","rows"} and d["version"]=="Z098.paper.1","root")
    need(len(d["rows"])==768,"length")
    hand=dict(outside_purpose=384,wrong_identity=192,unknown_clock=96,expired=32,
              outside_domain=32,contradiction=8,interval_unknown=8,needs_review=4,usable=12)
    need(d["counts"]==hand,"hand counts")
    reasons=("outside_purpose","wrong_identity","unknown_clock","expired","outside_domain",
             "contradiction","interval_unknown","needs_review","usable")
    accept={-1,0,1}
    counts=Counter()
    anchor={}
    for n,(s,i,k,a,o,b,p,r) in enumerate(product((False,True),(False,True),(False,True),(0,2,3),
                    (False,True),((0,0),(1,1),(1,2),(2,3)),(False,True),(False,True))):
        row=d["rows"][n]
        need(type(row["age"]) is int and all(type(row[z]) is bool for z in
                  ("scope","identity","clock","domain","prior_hold","review","use","next_hold")),f"row {n} types")
        pts=set(range(b[0],b[1]+1))
        masks=(not s,not i,not k,a not in {0,1,2},not o,
               not bool(pts&accept),not pts<=accept,p and not r,True)
        why=reasons[masks.index(True)]
        use=all(not q for q in masks[:-1])
        new=(s and not use) or (not s and p)
        want=dict(scope=s,identity=i,clock=k,age=a,domain=o,band=list(b),prior_hold=p,review=r,
                  reason=why,use=use,next_hold=new)
        need(row==want,f"row {n} differs")
        counts[why]+=1
        if i and k and o:
            anchor[(s,a,b,p,r)]=(why,use,new)
    need(dict(counts)==hand,"independent counts")
    need(anchor[(True,2,(1,1),False,False)]==("usable",True,False),"closed threshold")
    need(anchor[(True,3,(1,1),False,False)]==("expired",False,True),"expiration")
    need(anchor[(True,2,(1,2),False,True)]==("interval_unknown",False,True),"touch")
    need(anchor[(True,2,(2,3),False,True)]==("contradiction",False,True),"disjoint")
    need(anchor[(True,0,(0,0),True,False)]==("needs_review",False,True),"retained hold")
    need(anchor[(True,0,(0,0),True,True)]==("usable",True,False),"new review")
    need(anchor[(False,0,(0,0),False,True)]==("outside_purpose",False,False),"isolated scope")
    print("Z098: 768 independent set/mask traces; 12 paper-use only; hold/review anchors verified")

if __name__=="__main__":
    main()
