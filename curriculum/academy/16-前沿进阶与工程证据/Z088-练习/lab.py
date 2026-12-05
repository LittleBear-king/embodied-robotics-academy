import json
import sys
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import isqrt
from pathlib import Path

AX=((5,0),(3,4),(-4,3))
ORIG=((0,0),(2,-1))
PROB=((0,0),(1,2),(-1,3),(4,0))
WIT=(("good",2),("line",0),("mirror",-2))

def make_point(a,d,coord):
    u,v=coord
    return (Q(a[0])+Q(u*d[0]-v*d[1],5), Q(a[1])+Q(u*d[1]+v*d[0],5))

def encode(p):
    return [str(x) for x in p]

def solve(a,b,c,p,era,matched):
    if not era:
        return "wrong_era",None
    if not matched:
        return "wrong_id",None
    dx,dy=(b[0]-a[0],b[1]-a[1])
    if dx==0 and dy==0:
        return "bad_axis",None
    length=isqrt(dx*dx+dy*dy)
    if not length or length*length!=dx*dx+dy*dy:
        raise ValueError("outside toy exact-length grid")
    e=(Q(dx,length),Q(dy,length))
    n=(-e[1],e[0])
    side=(c[0]-a[0])*n[0]+(c[1]-a[1])*n[1]
    if side<=0:
        return ("line" if side==0 else "mirror"),None
    u=p[0]-a[0]
    v=p[1]-a[1]
    return "recover",encode((u*e[0]+v*e[1],u*n[0]+v*n[1]))

def report():
    rows=[]
    for d,a,q,(wit,v),era,matched,bad in product(AX,ORIG,PROB,WIT,
                                  (False,True),(False,True),(False,True)):
        b=a if bad else (a[0]+d[0],a[1]+d[1])
        c,p=make_point(a,d,(1,v)),make_point(a,d,q)
        state,est=solve(a,b,c,p,era,matched)
        rows.append([list(d),list(a),list(q),wit,era,matched,bad,list(b),encode(c),encode(p),state,est])
    a,d,q=(2,-1),(3,4),(-1,3)
    b=(5,3)
    c,p=make_point(a,d,(1,2)),make_point(a,d,q)
    w=(2,-1)
    shift=lambda pt:(pt[0]+w[0],pt[1]+w[1])
    anchors=dict(world=encode(p),side=str(5*Q(2)),shift_all=solve(*(shift(t) for t in (a,b,c,p)),True,True)[1],
                shift_probe=solve(a,b,c,shift(p),True,True)[1],
                mirror=solve(a,b,make_point(a,d,(1,-2)),p,True,True)[0])
    return dict(version="Z088.paper.1",rows=rows,counts=dict(Counter(r[10] for r in rows)),anchors=anchors)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
