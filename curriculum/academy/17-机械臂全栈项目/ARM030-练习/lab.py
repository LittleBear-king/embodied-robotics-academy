import argparse
import hashlib
import json
from fractions import Fraction as F
from math import isqrt
from pathlib import Path


def radical(q):
    a,b=isqrt(q.numerator),isqrt(q.denominator)
    return F(a,b) if a*a==q.numerator and b*b==q.denominator else None


def solve(a,b,row):
    x,y=row["target"];r=x*x+y*y
    if r<(a-b)**2 or r>(a+b)**2:
        return ["OUTSIDE",[],None]
    if r==0:
        return ["CONTINUUM_NOT_IN_WORKSHOP",[],None]
    d=F(a*a-b*b+r,2)
    discriminant=a*a*r-d*d
    eligible=[g for g in (("M",) if discriminant==0 else ("L","R")) if g in row["allow"]]
    if not eligible:
        return ["FILTERED_EMPTY",[],None]
    root=radical(discriminant)
    if root is None:
        return ["REPRESENTATION_UNSUPPORTED",[],None]
    nx,ny=row["near"];options=[]
    for g in eligible:
        t=root if g=="L" else -root if g=="R" else F(0)
        ex=(d*x-t*y)/r;ey=(d*y+t*x)/r
        cost=(ex-nx)**2+(ey-ny)**2
        options.append((g,str(ex),str(ey),cost))
    minimum=min(o[3] for o in options)
    chosen=[[g,ex,ey] for g,ex,ey,c in options if c==minimum]
    return ["TIED" if len(chosen)>1 else "CHOSEN",chosen,str(minimum)]


def report(workshop):
    source=workshop.read_bytes()
    w=json.loads(source); a,b=w["lengths"]
    return {"identity":hashlib.sha256(source).hexdigest(),"batch":w["batch"],
            "rows":{row["id"]:solve(a,b,row) for row in w["rows"]},
            "scope":"PUBLIC_SYNTHETIC_REPLAY","hardware":"NOT_RUN",
            "path":"NOT_CHECKED","real_workcell":"NOT_CHECKED"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workshop",type=Path,required=True)
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    result=report(args.workshop)
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
