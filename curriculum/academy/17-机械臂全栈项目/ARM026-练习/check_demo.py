import argparse
import itertools
import json
from pathlib import Path


def check(ok,reason):
    if not ok: raise SystemExit(reason)


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in zip(*b)) for row in a)


def rot(n):
    step=((0,-1,0),(1,0,0),(0,0,1))
    out=((1,0,0),(0,1,0),(0,0,1))
    for _ in range(n%4):
        out=mul(out,step)
    return out


def shift(x,y):
    return ((1,0,x),(0,1,y),(0,0,1))


def apply(a,h=(0,0,1)):
    return [sum(x*y for x,y in zip(row,h)) for row in a[:2]]


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    refs={
       "seed":[[0,4],[3,4],[1,0],[5,5],[1,0],[7,6]],
       "wrist":[[0,4],[3,4],[0,1],[2,6],[0,1],[1,8]],
       "orientation_only":[[0,4],[3,4],[0,1],[2,6],[-1,0],[0,5]],
       "changed_offset":[[0,4],[3,4],[0,1],[1,5],[0,1],[0,7]],
       "zero_offset":[[0,4],[3,4],[0,1],[3,4],[0,1],[2,6]],
       "zero_all":[[4,0],[7,0],[1,0],[9,1],[1,0],[11,2]],
       "wrapped":[[0,4],[3,4],[0,1],[2,6],[0,1],[1,8]],
       "missing":["UNKNOWN_TOOL"],
    }
    check(r["cards"]==refs,"paper cards mismatch")
    data={(a,b,c,tool):res for a,b,c,tool,res in r["grid"]}
    spec={"A":(2,1,0),"B":(2,1,1),"C":(1,2,0),"Z":(0,0,0)}
    keys=set(itertools.product(range(4),range(4),range(4),spec))
    check(len(r["grid"])==len(keys)==256 and set(data)==keys,"grid mismatch")
    for (a,b,c,tool),res in data.items():
        j1=mul(rot(a),shift(4,0))
        j2=mul(mul(j1,rot(b)),shift(3,0))
        flange=mul(j2,rot(c))
        x,y,n=spec[tool]
        tip=mul(mul(flange,shift(x,y)),rot(n))
        oracle=[apply(j1),apply(flange),apply(flange,(1,0,0)),
                apply(tip),apply(tip,(1,0,0)),apply(tip,(2,1,1))]
        check(oracle==res,"homogeneous point/direction mismatch")
        fx,fy=res[1]
        dx,dy=res[3][0]-fx,res[3][1]-fy
        u,v=res[2]
        check((u*dx+v*dy,-v*dx+u*dy)==(x,y),"offset recovery")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["tool_mounting"]=="NOT_VALIDATED" and r["collision"]=="NOT_CHECKED","scope")
    print("ARM026: 8 paper cards, 256 transform cells, synthetic only")
