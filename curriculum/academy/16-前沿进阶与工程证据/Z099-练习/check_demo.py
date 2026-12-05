import hashlib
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
        raise SystemExit("usage: check_demo.py BUNDLE_DIRECTORY")
    folder=Path(sys.argv[1])
    roles={"models.json":"model_contract","cases.json":"synthetic_examples","residuals.json":"derived_analysis"}
    allowed=set(roles)|{"manifest.json"}
    need(not folder.is_symlink() and folder.is_dir(),"bundle folder")
    need({p.name for p in folder.iterdir()}==allowed,"unexpected or missing entry")
    need(all(not (folder/name).is_symlink() and (folder/name).is_file() for name in allowed),"nonordinary entry")
    blobs={name:(folder/name).read_bytes() for name in sorted(allowed)}
    data={name:json.loads(text) for name,text in blobs.items()}
    want_files={name:dict(bytes=len(blobs[name]),sha256=hashlib.sha256(blobs[name]).hexdigest())
                for name in roles}
    need(data["manifest.json"]==dict(version="Z099.paper.1",source="made_from_scratch",
                                   purpose="offline_classroom",roles=roles,files=want_files),"manifest")
    need(data["models.json"]==dict(version="Z099.paper.1",source="made_from_scratch",
         scope="offline_classroom",deployment=False,models={"G1":{"offset":2,"slope":1},
         "G2":{"offset":2,"slope":2}},units="paper_points",
         residual="observation-minus-prediction",closed_band=[-1,1]),"model contract")
    cases=data["cases.json"]
    rpt=data["residuals.json"]
    need(set(cases)=={"rows"} and set(rpt)=={"rows","metrics","counts","shape"},"root fields")
    need(len(cases["rows"])==len(rpt["rows"])==192,"length")
    need(rpt["metrics"]==dict(n=24,bias="0",mae="4/3",mse="8/3",maximum=2),"hand metrics")
    table={"G1":[1,2,3,4],"G2":[0,2,4,6]}
    counts=Counter()
    values=[]
    for i,(m,x,delta,role,has,current) in enumerate(product(
            table,(-1,0,1,2),(-2,0,2),("fit_note","holdout"),(False,True),(False,True))):
        card=cases["rows"][i]
        row=rpt["rows"][i]
        prediction=table[m][x+1]
        # Construct the independent reference from table and fixed synthetic offsets.
        obs=prediction+delta if has else None
        need(card==dict(id=i,model=m,x=x,role=role,epoch="current" if current else "prior",
                        observation=obs),f"case {i}")
        gates=[role=="fit_note",not has,not current]
        labels=["not_holdout","missing","wrong_epoch"]
        if any(gates):
            need(row==dict(id=i,prediction=prediction,residual=None,state=labels[gates.index(True)]),
                 f"case {i} gate")
        else:
            e=row["residual"]
            need(type(e) is int and prediction+e==obs,f"case {i} reconstruction")
            state="inside" if e in {-1,0,1} else "outside"
            need(row==dict(id=i,prediction=prediction,residual=e,state=state),f"case {i} classification")
            values.append(e)
        counts[row["state"]]+=1
    need(dict(counts)==rpt["counts"]==dict(not_holdout=96,missing=48,wrong_epoch=24,inside=8,outside=16),
         "hand counts")
    need(len(values)==24 and sum(values)==0 and sum(map(abs,values))==32
         and sum(e*e for e in values)==64 and max(map(abs,values))==2,"integer moments")
    shape=rpt["shape"]
    need(shape==[dict(series=[-1,-1,1,1],variation=2),dict(series=[-1,1,-1,1],variation=6)],"shape anchors")
    for row in shape:
        v=row["series"]
        need(sum(abs(v[i]-v[i-1]) for i in range(1,len(v)))==row["variation"],"shape variation")
    print("Z099: four files; manifest and 192 independent residual rows; 24 admissible; signed/order anchors")

if __name__=="__main__":
    main()
