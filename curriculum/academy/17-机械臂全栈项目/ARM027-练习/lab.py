import argparse
import itertools
import json
from pathlib import Path

I=((1,0,0),(0,1,0),(0,0,1))
A=(0,0,1)
B=(0,1,0)


def mul(m,n):
    return tuple(tuple(sum(a*b for a,b in zip(row,col)) for col in zip(*n)) for row in m)


def apply(m,v):
    return tuple(sum(a*b for a,b in zip(row,v)) for row in m)


def cross(a,b):
    x,y,z=a;u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def axis_power(n,w,q):
    if sum(x*x for x in w)!=1:
        return None
    k=((0,-w[2],w[1]),(w[2],0,-w[0]),(-w[1],w[0],0))
    k2=mul(k,k)
    c,s=((1,0),(0,1),(-1,0),(0,-1))[n%4]
    r=tuple(tuple(I[i][j]+s*k[i][j]+(1-c)*k2[i][j] for j in range(3)) for i in range(3))
    d=tuple(x-y for x,y in zip(q,apply(r,q)))
    return r,d


def chain(a,b,p,q,reverse=False):
    transfers=[axis_power(a,A,p),axis_power(b,B,q)]
    twist=[list(A+tuple(-v for v in cross(A,p))),list(B+tuple(-v for v in cross(B,q)))]
    if reverse:
        transfers.reverse()
    r=((0,-1,0),(1,0,0),(0,0,1))
    o=(6,2,1)
    for m,d in reversed(transfers):
        r=mul(m,r)
        o=tuple(x+y for x,y in zip(apply(m,o),d))
    return [list(o),[list(x) for x in zip(*r)],twist]


def report():
    p=(2,0,0);q=(4,1,0)
    cards={
        "home":chain(0,0,p,q),
        "first":chain(1,0,p,q),
        "second":chain(0,1,p,q),
        "combined":chain(1,1,p,q),
        "swapped_product":chain(1,1,p,q,True),
        "axis_gauge":chain(1,1,(2,0,8),(4,9,0)),
        "invalid_axis":["INVALID_AXIS"] if axis_power(1,(0,0,2),p) is None else ["UNEXPECTED"],
    }
    return {"cards":cards,"grid":[[i,j,list(p),list(q),chain(i,j,p,q)] for i,j,p,q in
              itertools.product(range(4),range(4),((2,0,0),(-1,2,3)),((4,1,0),(1,2,3)))],
            "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","collision":"NOT_CHECKED"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
