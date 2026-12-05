import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

PROFILES={"inside":(0,1),"touch":(1,2),"outside":(2,3),"missing":None}

def encode(interval):
    return None if interval is None else list(map(str,interval))

def make_row(use,identity,independent,scope,prior,review,profile):
    prediction={"A":F(2*2,4),"B":F(2*3,4)}
    ref={"A":(F(1),F(2)),
         "B":None if PROFILES[profile] is None else tuple(prediction["B"]+z for z in PROFILES[profile])}
    residual={"A":None,"B":None}
    if use!="paper":
        status="no_physical_evidence"
    elif not identity:
        status="identity_unverified"
    elif not independent:
        status="reference_not_independent"
    else:
        for name,interval in ref.items():
            if interval is not None:
                residual[name]=tuple(v-prediction[name] for v in interval)
        b=residual["B"]
        if b is not None and (b[1]<-1 or b[0]>1):
            status="contradicted"
        elif not scope:
            status="uncovered_C"
        elif b is None:
            status="missing_B"
        elif not (-1<=b[0]<=b[1]<=1):
            status="undecided"
        elif prior and not review:
            status="await_review"
        else:
            status="paper_citable"
    return dict(use=use,identity=identity,independent=independent,scope=scope,
                prior_hold=prior,review=review,profile=profile,
                prediction={k:str(v) for k,v in prediction.items()},
                reference={k:encode(v) for k,v in ref.items()},
                residual={k:encode(v) for k,v in residual.items()},
                status=status,paper_permission=status=="paper_citable",physical_permission=False)

def report():
    rows=[make_row(*args) for args in product(("paper","physical"),*([(False,True)]*5),PROFILES)]
    return dict(version="Z100.paper.1",source="fictional_from_scratch",
                contract=dict(positions={"A":2,"B":3},separation=4,downward=2,reference_kind="synthetic",
                              residual="reference-minus-prediction",closed_band=[-1,1]),
                counts=dict(Counter(r["status"] for r in rows)),rows=rows)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
