import argparse
import json
from fractions import Fraction as F
from pathlib import Path
from math import isqrt

MODELS=((4,3),(3,4),(5,5))


def solve(a,b,x,y):
    if min(a,b)<=0:
        return ["INVALID",None,None,[]]
    r=x*x+y*y
    c=F(r-a*a-b*b,2*a*b)
    if c < -1:
        return ["INNER_NONE",str(c),None,[]]
    if c > 1:
        return ["OUTER_NONE",str(c),None,[]]
    if r == 0:
        return ["FOLDED_CONTINUUM","-1","0",[]]
    d=1-c*c
    kind="MERGED" if d==0 else "TWO"
    n,m=isqrt(d.numerator),isqrt(d.denominator)
    if n*n!=d.numerator or m*m!=d.denominator:
        return [kind,str(c),str(d),[]]
    s=F(n,m)
    pairs=[]
    for v in (s,-s) if s else (s,):
        u=a+b*c; w=b*v
        qx=(u*x+w*y)/r; qy=(u*y-w*x)/r
        pairs.append([str(z) for z in (qx,qy,c,v)])
    return [kind,str(c),str(d),pairs]


def report():
    return {
        "cards":{label:solve(*row) for label,row in {
            "twins":(4,3,3,4),"west":(4,3,-3,4),"outer":(4,3,7,0),
            "inner":(4,3,1,0),"reverse_inner":(3,4,1,0),"out":(4,3,8,0),
            "hole":(4,3,0,0),"fold_all":(5,5,0,0),
            "non_rational":(4,3,2,0),"invalid":(4,0,3,4),
        }.items()},
        "grid":[[a,b,x,y,solve(a,b,x,y)] for a,b in MODELS
                for x in range(-8,9) for y in range(-8,9)],
        "evidence":"SYNTHETIC_ONLY","orientation":"UNCONSTRAINED",
        "hardware":"NOT_RUN","path":"NOT_CHECKED","limits":"NOT_CHECKED",
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    out=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
