from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))


def scale(a,k):
    return tuple(k*x for x in a)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def one(B,C,D,k,velB,force):
    r=diff(C,B); s=diff(C,D)
    det=cross(r,s)
    p=add(C,scale(r,k))
    if det:
        n=dot(r,velB)
        vc=(n*s[1]/det,-n*s[0]/det)
        vp=add(vc,scale(diff(vc,velB),k))
        return (*p,det,*vc,*vp,dot(vp,force),dot(r,diff(vc,velB)),dot(s,vc))
    return (*p,det,*([None]*7))


def grid():
    for a,b,branch,k,u,v,fx,fy in product(range(1,5),range(5),(-1,1),(F(0),F(1,2),F(1)),(-1,0,1),(-1,0,1),(-1,1),(-1,1)):
        dy=F(branch*b)
        yield one((F(0),F(0)),(F(a),dy),(F(2*a),F(0)),k,(u,v),(fx,fy))


def main():
    out=Path(sys.argv[1])
    out.mkdir()
    b=(F(2),F(0)); d=(F(8),F(0)); v=(0,2); f=(2,-3)
    rows=list(grid())
    digest=sha256(("".join(";".join(map(str,r))+"\n" for r in rows)).encode()).hexdigest()
    def render(r): return [None if z is None else str(z) for z in r]
    result=dict(schema="Z070-paper-v1", upper=render(one(b,(F(5),F(4)),d,F(1,2),v,f)),
                lower=render(one(b,(F(5),F(-4)),d,F(1,2),v,f)), count=len(rows), digest=digest,
                crank_gap_squared=["36","244/5","100"], reach_labels=["two","two","touch"],
                midpoint_algebra=["-16","-16"], line_clearance="2", lower_clearance="-10",
                potential_change="12", kinetic_change="17/4", missing=["contact","observed_path"])
    (out/"report.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
