"""Synthetic scalar evidence only. No image or device access."""
from pathlib import Path
import json,sys

def row(gap, contour="visible", inner="visible", reason="synthetic"):
    return dict(gap=gap, contour=contour, inner=inner, reason=reason)

def cards():
    a=row(6)
    close=row(0,inner="occluded",reason="lid-covers-inner")
    cover=row(0,"occluded","occluded","toy-screen")
    return {
        "clear":[a,close,a],
        "screen":[a,cover,a],
        "not_labeled":[a,row(0,"unlabeled","unlabeled"),a],
        "missing":[a,None,a],
        "open_covered_inner":[a,row(6,inner="occluded"),a],
        "one_contour":[a,row(0,"partial","occluded"),a],
        "small_open":[a,row(1,inner="occluded"),a],
        "border":[a,row(2,inner="occluded"),a],
        "wider":[a,row(3,inner="occluded"),a],
        "negative_gap":[a,row(-1),a],
        "absent_gap":[a,row(None),a],
        "reopen_unknown":[a,close,None],
        "run":[a,close,close,a],
        "split":[a,close,None,close,a],
        "forged":[a,row(0,"inferred","occluded"),a],
    }

def evaluate(r):
    if r is None:
        return [None,None,None,"missing-frame"]
    i={"visible":1,"occluded":0,"unlabeled":None}[r["inner"]]
    q=r["gap"]
    direct=r["contour"]=="visible" and type(q)==int and q>=0
    if not direct:
        return [0,i,None,r["contour"] if r["contour"]!="visible" else "invalid-gap"]
    return [1,i,"closed" if q<=1 else "open" if q>=3 else None,
            "direct" if q!=2 else "indeterminate-gap"]

def bursts(seq):
    run=[]
    active=None
    for n,f in enumerate(seq):
        s=f[2]
        if s=="open":
            if active is not None:
                run.append([active,n-1])
            active=None
        elif s is None:
            active=None
        elif n and seq[n-1][2]=="open":
            active=n
    return run

def main():
    raw=cards()
    masks={k:[evaluate(x) for x in v] for k,v in raw.items()}
    out=json.dumps(dict(raw=raw,masks=masks,bursts={k:bursts(v) for k,v in masks.items()}),
                   sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:
        print(out,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]); p.mkdir()
        (p/"report.json").write_text(out,encoding="utf8")
    else:
        raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":
    main()
