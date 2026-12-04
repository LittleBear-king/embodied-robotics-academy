import argparse
import json
from fractions import Fraction as F
from pathlib import Path

POINTS = (-4,0,2,3,4,5,6,8,12,None)
TRAIN = {"train-a":2,"train-b":6}
HELD = {"held-a":8,"held-b":12}

def clip(x,a,b):
    return min(b,max(a,x))

def case(first, limits, fit):
    mean=sum(map(F,fit.values()))/len(fit)
    rows=[]
    for x in POINTS:
        if x is None:
            u=y=passed=None
        elif first=="normalize":
            u=(F(x)-mean)/2
            y=clip(u,*limits)
            passed=y>=F(1,2)
        else:
            u=clip(F(x),*limits)
            y=(u-mean)/2
            passed=y>=F(1,2)
        rows.append(dict(raw=x, first_value=None if u is None else str(u),
                         value=None if y is None else str(y), passed=passed))
    observed=sum(r["passed"] is not None for r in rows)
    passed=sum(r["passed"] is True for r in rows)
    return dict(first=first,limits=list(limits),fit_ids=list(fit),mean=str(mean),rows=rows,
                observed=observed,missing=len(rows)-observed,passed=passed,rate=str(F(passed,observed)))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report={
        "reference":case("normalize",(-1,1),TRAIN),
        "wrong_swap":case("clip_raw",(-1,1),TRAIN),
        "equivalent":case("clip_raw",(2,6),TRAIN),
        "mixed_fit":case("normalize",(-1,1),TRAIN | HELD),
    }
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()

