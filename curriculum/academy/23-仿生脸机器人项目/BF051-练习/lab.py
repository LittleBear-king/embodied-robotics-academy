"""Synthetic pose-card acceptance only."""
from pathlib import Path
import json,sys

FIELDS=("left_corner","right_corner","brow","aperture","jaw_mark")
BANDS={
"neutral":((0,0),(0,0),(0,0),(0,0),(0,0)),
"smile":((2,4),(2,4),(-1,1),(-1,1),(-1,1)),
"surprise":((-1,1),(-1,1),(2,4),(3,5),(2,4)),
}
REF=(5,7,2,3,4)

def cases():
    a=[7,9,2,3,4]
    b=[5,7,4,6,6]
    def r(kind,x,**extra):
        return dict(kind=kind,values=x,reference=REF,scope="card-v1",**extra)
    return {
      "neutral":r("neutral",REF),"smile":r("smile",a),"surprise":r("surprise",b),
      "upper_limits":r("smile",[9,11,3,4,5]),
      "one_corner":r("smile",[7,7,2,3,4]),"asymmetric":r("smile",[7,11,2,3,4]),
      "missing_corner":r("smile",[7,None,2,3,4]),"negative":r("smile",[3,9,2,3,4]),
      "gape_without_jaw":r("surprise",[5,7,4,6,4]),
      "jaw_without_gap":r("surprise",[5,7,4,3,6]),
      "drift_neutral":r("neutral",[5,7,3,3,4]),
      "foreign_reference":r("smile",a,baseline_scope="old"),
      "orientation_unknown":r("smile",a,orientation=False),
      "hold_from_request":r("smile",a,observed=False),
    }

def derive(r):
    if r.get("baseline_scope",r["scope"])!=r["scope"]:
        return dict(status="unknown",errors=["scope"],delta=None)
    if not r.get("orientation",True) or not r.get("observed",True):
        return dict(status="unknown",errors=["orientation" if not r.get("orientation",True)
                                           else "request-only"],delta=None)
    d=[x-y if x is not None else None for x,y in zip(r["values"],r["reference"])]
    flags=[]
    for k,t,(l,u) in zip(FIELDS,d,BANDS[r["kind"]]):
        if t is not None and not l<=t<=u:
            flags.append(k)
    if r["kind"]=="smile" and None not in d[:2] and abs(d[0]-d[1])>1:
        flags.append("symmetry")
    return dict(status="unknown" if None in d else "fail" if flags else "pass",
                errors=flags+["missing:"+k for k,v in zip(FIELDS,d) if v is None],delta=d)

def main():
    r=cases()
    t=json.dumps(dict(raw=r,result={k:derive(v) for k,v in r.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(t,encoding="utf-8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
