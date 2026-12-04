import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

PARTS=(
    ("shell-01","arm",2,(1,0,0),(1,2,3)),
    ("stator-01","arm",1,(0,1,0),(1,1,1)),
    ("rotor-01","wrist",1,(0,0,0),(2,2,2)),
)
BODIES=("arm","wrist")
COEFF=((0,0),(1,1),(2,2),(0,1),(0,2),(1,2))


def body(rows):
    if not rows:
        return ["NO_RECORD",None,None,None]
    if any(m is None for _,_,m,p,j in rows):
        return ["MASS_UNKNOWN",None,None,None]
    m=sum(r[2] for r in rows)
    if any(p is None for _,_,s,p,j in rows):
        return ["CENTER_UNKNOWN",str(m),None,None]
    c=tuple(F(sum(s*p[k] for _,_,s,p,j in rows),m) for k in range(3))
    if any(j is None for _,_,s,p,j in rows):
        return ["TENSOR_UNKNOWN",str(m),list(map(str,c)),None]
    out=[F(0) for _ in COEFF]
    for _,_,s,p,j in rows:
        d=[x-y for x,y in zip(p,c)]
        r2=sum(x*x for x in d)
        for v,(i,k) in enumerate(COEFF):
            out[v]+=(j[i]+s*(r2-d[i]*d[k])) if i==k else -s*d[i]*d[k]
    return ["COMPLETE_SYNTHETIC",str(m),list(map(str,c)),list(map(str,out))]


def assemble(rows):
    if len({r[0] for r in rows})!=len(rows):
        return {"gate":"DUPLICATE_ID","bodies":{}}
    if any(r[1] not in BODIES for r in rows):
        return {"gate":"UNKNOWN_OWNER","bodies":{}}
    return {"gate":"LEDGER_READY","bodies":{b:body([r for r in rows if r[1]==b]) for b in BODIES}}


def report():
    h,s,z=PARTS
    def changed(r,k,value):
        return tuple(value if i==k else v for i,v in enumerate(r))
    return {
      "cards":{
        "normal":assemble(PARTS),
        "wrong_owner":assemble((h,changed(s,1,"wrist"),z)),
        "missing_mass":assemble((h,changed(s,2,None),z)),
        "missing_center":assemble((h,changed(s,3,None),z)),
        "missing_tensor":assemble((h,changed(s,4,None),z)),
        "duplicate":assemble(PARTS+(s,)),
        "unassigned":assemble((h,changed(s,1,None),z)),
        "wrist_no_record":assemble((h,s)),
      },
      "grid":[[m,n,x,y,z,body((
            ("a","arm",m,(x,y,0),(0,0,0)),("b","arm",n,(0,0,z),(0,0,0))))]
            for m,n,x,y,z in itertools.product((1,2,3),(1,2),(-1,0,1),(-1,0,1),(-1,0,1))],
      "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","units":"PAPER_UNITS",
      "tensor_order":["xx","yy","zz","xy","xz","yz"],"actual_fit":"NOT_CHECKED"
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    r=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
