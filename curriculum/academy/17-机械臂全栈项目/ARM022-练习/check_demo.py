import argparse
import itertools
import json
from fractions import Fraction as F
from math import isqrt
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("report",type=Path)
    v=json.loads(p.parse_args().report.read_text())
    cards = {
       "twins":["TWO","0","1",[["24/25","7/25","0","1"],["0","1","0","-1"]]],
       "west":["TWO","0","1",[["0","1","0","1"],["-24/25","7/25","0","-1"]]],
       "outer":["MERGED","1","0",[["1","0","1","0"]]],
       "inner":["MERGED","-1","0",[["1","0","-1","0"]]],
       "reverse_inner":["MERGED","-1","0",[["-1","0","-1","0"]]],
       "out":["OUTER_NONE","13/8",None,[]],
       "hole":["INNER_NONE","-25/24",None,[]],
       "fold_all":["FOLDED_CONTINUUM","-1","0",[]],
       "non_rational":["TWO","-7/8","15/64",[]],
       "invalid":["INVALID",None,None,[]],
    }
    check(v["cards"]==cards,"manual card mismatch")
    rows={(a,b,x,y):res for a,b,x,y,res in v["grid"]}
    keys={(a,b,x,y) for (a,b),x,y in itertools.product(((4,3),(3,4),(5,5)),range(-8,9),range(-8,9))}
    check(len(v["grid"])==len(keys)==867 and set(rows)==keys,"grid mismatch")
    for (a,b,x,y),(kind,c,d,branches) in rows.items():
        r=x*x+y*y
        lo,hi=(a-b)**2,(a+b)**2
        expected=("INNER_NONE" if r<lo else "OUTER_NONE" if r>hi else
                  "FOLDED_CONTINUUM" if r==0 else "MERGED" if r in (lo,hi) else "TWO")
        check(kind==expected and F(c)==F(r-a*a-b*b,2*a*b),"reach/class mismatch")
        if kind.endswith("_NONE") or r==0:
            check(not branches and (d=="0" if r==0 and lo==0 else d is None),"unreachable/continuum semantics")
            continue
        # Heron's triangle determinant yields  (2ab sin(q2))^2.
        det=(hi-r)*(r-lo)
        check(F(d)==F(det,(2*a*b)**2),"triangle discriminant mismatch")
        exact=isqrt(det)**2==det
        check(len(branches)==((2 if kind=="TWO" else 1) if exact else 0),"representation mismatch")
        signs=[]
        for cx,sx,cy,sy in (map(F,b) for b in branches):
            hx,hy=a*cx,a*sx
            vx,vy=x-hx,y-hy
            check(cx*cx+sx*sx==1,"shoulder not unit")
            check(vx*vx+vy*vy==b*b and hx*vx+hy*vy==a*b*cy,"circle/dot mismatch")
            check(hx*vy-hy*vx==a*b*sy,"side mismatch")
            signs.append((sy>0)-(sy<0))
        if exact:
            check(signs==([1,-1] if kind=="TWO" else [0]),"nonunique branch")
    check(v["evidence"]=="SYNTHETIC_ONLY" and v["orientation"]=="UNCONSTRAINED"
          and v["hardware"]=="NOT_RUN" and v["limits"]==v["path"]=="NOT_CHECKED","scope mismatch")
    print("ARM022: 10 paper cards, 867 classification cells, synthetic only")
