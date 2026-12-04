import argparse
import itertools
import json
from pathlib import Path


def check(ok,reason):
    if not ok: raise SystemExit(reason)


def quarter(u,axis):
    x,y,z=u
    return (-y,x,z) if axis=="z" else (z,y,-x)


def orbit(u,q,k,axis):
    d=tuple(x-y for x,y in zip(u,q))
    for _ in range(k%4):
        d=quarter(d,axis)
    return tuple(x+y for x,y in zip(d,q))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    s=[[0,0,1,0,-2,0],[0,1,0,0,0,4]]
    home=[[0,1,0],[-1,0,0],[0,0,1]]
    refs={
        "home":[[6,2,1],home,s],
        "first":[[0,4,1],[[-1,0,0],[0,-1,0],[0,0,1]],s],
        "second":[[5,2,-2],[[0,1,0],[0,0,1],[1,0,0]],s],
        "combined":[[0,3,-2],[[-1,0,0],[0,0,1],[0,1,0]],s],
        "swapped_product":[[5,4,4],[[0,0,1],[0,-1,0],[1,0,0]],s],
        "axis_gauge":[[0,3,-2],[[-1,0,0],[0,0,1],[0,1,0]],s],
        "invalid_axis":["INVALID_AXIS"],
    }
    check(r["cards"]==refs,"manual cards")
    data={(i,j,tuple(p),tuple(q)):row for i,j,p,q,row in r["grid"]}
    keys=set(itertools.product(range(4),range(4),((2,0,0),(-1,2,3)),((4,1,0),(1,2,3))))
    check(len(r["grid"])==len(keys)==64 and set(data)==keys,"grid")
    for (i,j,p,q),(origin,basis,twist) in data.items():
        def move(v):
            return orbit(orbit(v,q,j,"y"),p,i,"z")
        o=(6,2,1)
        marks=tuple(tuple(x+y for x,y in zip(o,u)) for u in home)
        want=move(o)
        dirs=[[x-y for x,y in zip(move(m),want)] for m in marks]
        check(origin==list(want) and basis==dirs,"point orbit mismatch")
        check(twist==[[0,0,1,p[1],-p[0],0],[0,1,0,-q[2],0,q[0]]],"screw axes mismatch")
        check(orbit(p,p,i,"z")==p and orbit(q,q,j,"y")==q,"fixed points")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["collision"]=="NOT_CHECKED","scope")
    print("ARM027: 7 paper cards, 64 space-chain cases, synthetic only")
