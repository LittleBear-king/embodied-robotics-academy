import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

AXES=((1,0),(0,1),(-1,0),(0,-1))
MODELS=((4,3),(2,5))
STEPS=(F(1,2),F(1,4),F(1,8),F(1,16))


def mul(a,b):
    return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]


def point(q,r,a,b):
    u=mul(q,r)
    return tuple(a*i+b*j for i,j in zip(q,u))


def rot(step):
    t=step/2
    return (1-t*t)/(1+t*t),2*t/(1+t*t)


def sample(q,r,a,b,col,h):
    if h<=0 or col not in (0,1):
        return ["INVALID"]
    pos=[q,r]; neg=pos.copy()
    pos[col]=mul(pos[col],rot(h))
    neg[col]=mul(neg[col],rot(-h))
    p=point(*pos,a,b); n=point(*neg,a,b)
    p0=point(q,r,a,b)
    el=(a*q[0],a*q[1])
    v=p0 if col==0 else tuple(x-y for x,y in zip(p0,el))
    j=(-v[1],v[0])
    dc=tuple((x-y)/(2*h) for x,y in zip(p,n))
    df=tuple((x-y)/h for x,y in zip(p,p0))
    return [[str(x) for x in row] for row in (p0,j,dc,df)]


def report():
    return {
        "grid":[[a,b,k,l,c,str(h),sample(AXES[k],AXES[l],a,b,c,h)]
                for (a,b),k,l,c,h in itertools.product(MODELS,range(4),range(4),range(2),STEPS)],
        "cards":{
            "shoulder":sample(AXES[1],AXES[3],4,3,0,F(1,2)),
            "elbow":sample(AXES[1],AXES[3],4,3,1,F(1,2)),
            "elbow_finer":sample(AXES[1],AXES[3],4,3,1,F(1,4)),
            "straight":sample(AXES[0],AXES[0],4,3,0,F(1,2)),
            "zero_invalid":sample(AXES[1],AXES[3],4,3,1,F(0)),
            "column_invalid":sample(AXES[1],AXES[3],4,3,2,F(1,2)),
        },
        "parameter":"h=2*tan(delta/2)","evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN",
        "cartesian_time_derivative":"NOT_MEASURED","collision":"NOT_CHECKED",
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
