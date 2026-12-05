import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def pack():
    slopes={"G1":1,"G2":2}
    models=dict(version="Z099.paper.1",source="made_from_scratch",scope="offline_classroom",
                deployment=False,models={k:{"offset":2,"slope":v} for k,v in slopes.items()},
                units="paper_points",residual="observation-minus-prediction",closed_band=[-1,1])
    cases=[]; out=[]
    for i,(m,x,offset,role,has,current) in enumerate(product(
            slopes,(-1,0,1,2),(-2,0,2),("fit_note","holdout"),(False,True),(False,True))):
        p=2+slopes[m]*x
        y=p+offset if has else None
        cases.append(dict(id=i,model=m,x=x,role=role,epoch="current" if current else "prior",
                          observation=y))
        e=None
        if role!="holdout":
            state="not_holdout"
        elif y is None:
            state="missing"
        elif not current:
            state="wrong_epoch"
        else:
            e=y-p
            state="inside" if -1<=e<=1 else "outside"
        out.append(dict(id=i,prediction=p,residual=e,state=state))
    values=[r["residual"] for r in out if r["residual"] is not None]
    shape=[[-1,-1,1,1],[-1,1,-1,1]]
    residuals=dict(rows=out,metrics=dict(n=len(values),bias=str(F(sum(values),len(values))),
                 mae=str(F(sum(map(abs,values)),len(values))),
                 mse=str(F(sum(v*v for v in values),len(values))),maximum=max(map(abs,values))),
                 counts=dict(Counter(r["state"] for r in out)),
                 shape=[dict(series=v,variation=sum(abs(b-a) for a,b in zip(v,v[1:]))) for v in shape])
    return {"models.json":models,"cases.json":{"rows":cases},"residuals.json":residuals}

def save(p,obj):
    data=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode("utf-8")
    p.write_bytes(data)
    return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    entries={name:save(p/name,obj) for name,obj in pack().items()}
    save(p/"manifest.json",dict(version="Z099.paper.1",source="made_from_scratch",
                               purpose="offline_classroom",roles={"models.json":"model_contract",
                               "cases.json":"synthetic_examples","residuals.json":"derived_analysis"},
                               files=entries))

if __name__=="__main__":
    main()
