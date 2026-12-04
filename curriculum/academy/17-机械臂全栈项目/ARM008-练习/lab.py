"""Paper 2R endpoints and conservative link box overlap; not a planner."""
import argparse
from fractions import Fraction as F
from pathlib import Path
from math import isqrt
import json

FRAME="paper-table-v2"
ORIGIN=(F(0),F(0))
UPPER=(0,2,1,3)
LOWER=(0,-3,1,-2)
TOUCH=(2,3,3,4)
ALLOWED={"up","down","right","left","any"}

def sqrtq(h):
    n,d=isqrt(h.numerator),isqrt(h.denominator)
    if n*n!=h.numerator or d*d!=h.denominator:
        return None
    return F(n,d)

def split_elbows(p):
    x,y=p
    q=x*x+y*y
    a=(q+16)/(2*q)
    h=sqrtq(25/q-a*a)
    if h is None:
        return None
    return [(a*x-s*h*y,a*y+s*h*x) for s in ((1,-1) if h else (0,))]

def direction(p,e,desired):
    x,y=p[0]-e[0],p[1]-e[1]
    return (desired=="any" or desired=="up" and x==0 and y>0
            or desired=="down" and x==0 and y<0
            or desired=="right" and y==0 and x>0
            or desired=="left" and y==0 and x<0)

def overlaps(a,b,r):
    x0,x1=sorted((a[0],b[0]))
    y0,y1=sorted((a[1],b[1]))
    l,d,u,t=r
    return max(x0,l)<=min(x1,u) and max(y0,d)<=min(y1,t)

def evaluate(xy,desired,rects,frame=FRAME):
    if frame!=FRAME or desired not in ALLOWED:
        return dict(state="CONTEXT_REJECT")
    x,y=p=tuple(map(F,xy))
    q=x*x+y*y
    if not 4<=q<=64:
        return dict(state="RADIAL_UNREACHABLE",r2=str(q))
    es=split_elbows(p)
    if es is None:
        return dict(state="EXACT_BRANCH_UNSUPPORTED",r2=str(q))
    fs=[e for e in es if direction(p,e,desired)]
    if not fs:
        return dict(state="ORIENTATION_RESTRICTED",branch_count=len(es))
    if rects is None:
        return dict(state="OBSTACLE_EVIDENCE_UNKNOWN")
    if any(not (l<=u and d<=t) for l,d,u,t in rects):
        return dict(state="OBSTACLE_CONTRACT_REJECT")
    out=[]
    for e in fs:
        risk=any(overlaps(ORIGIN,e,r) or overlaps(e,p,r) for r in rects)
        out.append(dict(elbow=list(map(str,e)),possible_interference=risk))
    return dict(state="PAPER_CLEAR_WITNESS" if any(not x["possible_interference"] for x in out)
                else "POSSIBLE_INTERFERENCE",branches=out)

def report():
    target=(4,0)
    return dict(contract="ARM008-paper-v1",hardware="NOT_RUN",path="NOT_CHECKED",cases={
       "inside_hole":evaluate((1,0),"any",()),
       "outside":evaluate((9,0),"any",()),
       "axis_incompatible":evaluate(target,"right",()),
       "only_up":evaluate(target,"up",(UPPER,)),
       "upper_box_only":evaluate(target,"down",(UPPER,)),
       "other_branch_clear":evaluate(target,"any",(UPPER,)),
       "both_suspects":evaluate(target,"any",(UPPER,LOWER)),
       "touch_is_suspect":evaluate(target,"down",(TOUCH,)),
       "no_obstacle_map":evaluate(target,"up",None),
       "invalid_rectangle":evaluate(target,"up",((2,4,1,5),)),
       "wrong_frame":evaluate(target,"up",(),"paper-camera"),
       "inside_ideal_irrational":evaluate((3,0),"any",()),
       "outer_single_branch":evaluate((8,0),"right",()),
    })


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
