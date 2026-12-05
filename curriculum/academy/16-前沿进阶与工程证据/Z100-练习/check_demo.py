import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    doc=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(doc)=={"version","source","contract","rows","counts"} and
         doc["version"]=="Z100.paper.1" and doc["source"]=="fictional_from_scratch","root")
    c=doc["contract"]
    need(c==dict(positions={"A":2,"B":3},separation=4,downward=2,reference_kind="synthetic",
                 residual="reference-minus-prediction",closed_band=[-1,1]),"contract")
    need(len(doc["rows"])==256,"row count")
    hand=dict(no_physical_evidence=128,identity_unverified=64,reference_not_independent=32,
              contradicted=8,uncovered_C=12,missing_B=4,undecided=4,await_review=1,paper_citable=3)
    need(doc["counts"]==hand,"hand totals")
    # Moment about the right support determines the left reaction.
    left={k:F(2*(4-x),4) for k,x in c["positions"].items()}
    right={k:2-f for k,f in left.items()}
    need(right=={"A":F(1),"B":F(3,2)},"hand forces")
    B={"inside":["3/2","5/2"],"touch":["5/2","7/2"],
       "outside":["7/2","9/2"],"missing":None}
    band={-1,0,1}
    counts=Counter()
    memo={}
    for n,(use,i,d,s,p,r,profile) in enumerate(product(("paper","physical"),*([(False,True)]*5),B)):
        row=doc["rows"][n]
        need(all(type(row[k]) is bool for k in
               ("identity","independent","scope","prior_hold","review","paper_permission","physical_permission")),
             f"row {n} types")
        refs={"A":["1","2"],"B":B[profile]}
        admissible=(use=="paper" and i and d)
        residual={"A":None,"B":None}
        if admissible:
            for name,iv in refs.items():
                if iv is not None:
                    residual[name]=[str(F(z)-right[name]) for z in iv]
        if residual["B"] is None:
            samples=None
        else:
            lo,hi=map(int,residual["B"])
            samples=set(range(lo,hi+1))
        failures=(use=="physical",not i,not d,samples is not None and not bool(samples&band),
                  not s,samples is None,samples is not None and not samples<=band,p and not r,True)
        keys=("no_physical_evidence","identity_unverified","reference_not_independent",
              "contradicted","uncovered_C","missing_B","undecided","await_review","paper_citable")
        verdict=keys[failures.index(True)]
        need(row==dict(use=use,identity=i,independent=d,scope=s,prior_hold=p,review=r,profile=profile,
                       prediction={k:str(v) for k,v in right.items()},reference=refs,residual=residual,
                       status=verdict,paper_permission=verdict=="paper_citable",physical_permission=False),
             f"row {n} differs")
        counts[verdict]+=1
        memo[(use,i,d,s,p,r,profile)]=verdict
    need(dict(counts)==hand,"independent totals")
    for x,expected in [
        (("paper",True,True,True,False,False,"inside"),"paper_citable"),
        (("physical",True,True,True,False,False,"inside"),"no_physical_evidence"),
        (("paper",True,True,True,True,False,"inside"),"await_review"),
        (("paper",True,True,True,True,True,"inside"),"paper_citable"),
        (("paper",True,True,False,False,False,"outside"),"contradicted"),
        (("paper",True,True,True,False,False,"touch"),"undecided"),
        (("paper",True,True,True,False,False,"missing"),"missing_B")]:
        need(memo[x]==expected,"hand defense anchor")
    print("Z100: 256 independent force/interval/mask rows; 3 paper-only citations; no physical permissions")

if __name__=="__main__":
    main()
