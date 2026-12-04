import argparse
import itertools
import json
from fractions import Fraction as F
from math import isqrt
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


def area(T,L,A):
    # Exact integral of a piecewise-affine envelope via its partition points.
    cuts=sorted({F(0),T,T/2,*[x for x in (L/A,T-L/A) if 0<x<T]})
    heights=[min(L,A*x,A*(T-x)) for x in cuts]
    return sum((y-x)*(u+v)/2 for x,y,u,v in zip(cuts,cuts[1:],heights,heights[1:]))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    refs={
       "trapezoid":["PAPER_FITS","TRAPEZOID","1/2","1/2",[1],[0],"9","3"],
       "short_motion":["PAPER_SHORT","TRAPEZOID","1/2","1/2",[1],[0],"9","11/4"],
       "edge":["PAPER_FITS","BOUNDARY","1","1",[1],[0],"4","2"],
       "triangle":["PAPER_FITS","TRIANGULAR","2","3",[1],[0],"4/3","2"],
       "tight_triangle":["PAPER_FITS","TRIANGULAR","2","3",[1],[0],"4/3","7/5"],
       "reserve_over":["RESERVE_EXCEEDS_TOTAL"],"idle_unknown":["PAPER_FITS","NO_MOVE",None,None,[],[],"0","0"],
       "moved_unknown":["LIMIT_UNKNOWN"],"bad_cap":["INVALID_LIMIT"],"bad_time":["INVALID_TIME"],
       "speed_tie":["PAPER_FITS","TRIANGULAR","1","3/4",[0,1],[0],"16/3","3"],
    }
    check(r["cards"]==refs,"manual cards")
    rows={(x,y,F(t),F(d)):res for x,y,t,d,res in r["grid"]}
    keys=set(itertools.product((0,1,3,6),(-8,-4,-2,0),map(F,("1","2","3","4","5")),map(F,("0","1","2"))))
    check(len(r["grid"])==len(keys)==240 and set(rows)==keys,"grid")
    for (x,y,t,d),res in rows.items():
        budget=t-d
        if budget<0:
            check(res==["RESERVE_EXCEEDS_TOTAL"],"reserve");continue
        if not (x or y):
            check(res==["PAPER_FITS","NO_MOVE",None,None,[],[],"0",str(budget)],"idle");continue
        status,shape,vl,al,vi,ai,t2,bb=res
        cap,acc,ts=F(vl),F(al),F(t2)
        check(bb==str(budget),"budget")
        axes=[(i,abs(k),vs,as_) for i,k,vs,as_ in ((0,x,4,3),(1,y,4,8)) if k]
        check(vi==[i for i,k,v,a in axes if k*cap==v] and vi and all(k*cap<=v for i,k,v,a in axes),"v binding")
        check(ai==[i for i,k,v,a in axes if k*acc==a] and ai and all(k*acc<=a for i,k,v,a in axes),"a binding")
        check(status==("PAPER_FITS" if area(budget,cap,acc)>=1 else "PAPER_SHORT"),"area reachability")
        cross=(2*cap/acc)**2
        check(shape==("TRIANGULAR" if ts<cross else "BOUNDARY" if ts==cross else "TRAPEZOID"),"regime")
        n,m=isqrt(ts.numerator),isqrt(ts.denominator)
        if n*n==ts.numerator and m*m==ts.denominator:
            check(area(F(n,m),cap,acc)==1,"minimum time area")
        else:
            check(ts*acc==4 and ts<cross,"irrational triangular root")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["dynamics"]==r["collision"]=="NOT_CHECKED" and r["path"]=="AFFINE_PAPER_ONLY","scope")
    print("ARM033: 11 paper cases, 240 budget cells, synthetic only")
