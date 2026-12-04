import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    d=json.loads(p.parse_args().report.read_text())
    expected={
       "shoulder":[["3","4"],["-4","3"],["-64/17","48/17"],["-76/17","32/17"]],
       "elbow":[["3","4"],["0","3"],["0","48/17"],["-12/17","48/17"]],
       "elbow_finer":[["3","4"],["0","3"],["0","192/65"],["-24/65","192/65"]],
       "straight":[["7","0"],["0","7"],["0","112/17"],["-28/17","112/17"]],
       "zero_invalid":["INVALID"],"column_invalid":["INVALID"],
    }
    check(d["cards"]==expected,"paper mismatch")
    grid={(a,b,k,l,c,F(h)):data for a,b,k,l,c,h,data in d["grid"]}
    keys={(a,b,k,l,c,h) for (a,b),k,l,c,h in itertools.product(((4,3),(2,5)),
                 range(4),range(4),range(2),map(F,("1/2","1/4","1/8","1/16")))}
    check(len(d["grid"])==len(keys)==256 and set(grid)==keys,"grid mismatch")
    u=((1,0),(0,1),(-1,0),(0,-1))
    for (a,b,k,l,c,h),data in grid.items():
        p0,j,center,forward=[tuple(map(F,row)) for row in data]
        distal=u[(k+l)%4]
        full=tuple(a*s+b*t for s,t in zip(u[k],distal))
        moment=full if c==0 else tuple(b*t for t in distal)
        tangent=(moment[1]*-1,moment[0])
        den=1+h*h/4
        check(p0==full and j==tangent,"geometry")
        check(tuple(den*x for x in center)==tangent,"central scale")
        check(tuple(den*x+h/2*t for x,t in zip(forward,moment))==tangent,"one-sided radial term")
    check(d["evidence"]=="SYNTHETIC_ONLY" and d["hardware"]=="NOT_RUN" and
          d["parameter"]=="h=2*tan(delta/2)" and d["cartesian_time_derivative"]=="NOT_MEASURED" and
          d["collision"]=="NOT_CHECKED","scope mismatch")
    print("ARM024: 6 exact cards, 256 difference cells, synthetic only")
