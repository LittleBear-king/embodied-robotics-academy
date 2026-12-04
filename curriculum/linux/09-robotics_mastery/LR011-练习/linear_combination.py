import argparse
import itertools
import json
from fractions import Fraction as F


def require(condition,label):
    if not condition:
        raise ValueError(label)


def pair(a,b,weights):
    u,v=weights
    return tuple(u*x+v*y for x,y in zip(a,b))


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def solve(a,b,w):
    d=cross(a,b)
    if d:
        return "unique",(F(cross(w,b),d),F(cross(a,w),d))
    require(a!=(0,0) or b!=(0,0),"zero basis unsupported")
    ref=a if a!=(0,0) else b
    return ("many" if cross(ref,w)==0 else "none"),None


def point(p):
    x,y=p
    return 4-y,x-2


def mix_points(a,b,weights):
    require(sum(weights)==1,"weights must sum to one")
    return pair(a,b,weights)


def enc(v):
    return [str(F(x)) for x in v]


def run():
    a,b,c=(2,1),(1,2),(4,2)
    where=pair(a,b,(3,-1))
    fit=solve(a,b,where)
    require(where==(5,1) and fit==("unique",(3,-1)),"anchor")
    dot=(sum(v*w for v,w in zip(a,where)),sum(v*w for v,w in zip(b,where)))
    require(dot==(11,7) and pair(a,b,dot)==(29,25),"dot counterexample")
    require(solve(a,c,(6,3))==("many",None),"dependent")
    require(pair(a,c,(3,0))==pair(a,c,(1,1))==(6,3),"two witnesses")
    require(solve(a,c,where)==("none",None),"out of span")
    p,q=(1,2),(3,-2)
    weights=(F(1,4),F(3,4))
    blend=mix_points(p,q,weights)
    require(blend==(F(5,2),-1) and point(blend)==mix_points(point(p),point(q),weights),
            "affine closure")
    faulty=pair(point(p),point(q),(1,1))
    shift=tuple(a-b for a,b in zip(faulty,point(pair(p,q,(1,1)))))
    require(shift==(4,-2),"affine wrong sum")
    n=0
    for x,y in itertools.product(range(-10,11),repeat=2):
        goal=pair(a,b,(x,y))
        actual=solve(a,b,goal)
        independently=(F(2*goal[0]-goal[1],3),F(2*goal[1]-goal[0],3))
        require(actual==("unique",independently) and independently==(x,y),"grid")
        n+=1
    errors=(
        (lambda: mix_points(p,q,(1,1)),"weights must sum to one"),
        (lambda: solve((0,0),(0,0),where),"zero basis unsupported"),
    )
    for fn,label in errors:
        try:
            fn()
        except ValueError as exc:
            require(str(exc)==label,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"vector":enc(where),"coefficients":enc(fit[1]),"raw_dot":enc(dot),
            "raw_dot_reconstruction":enc(pair(a,b,dot)),"rank_cases":["unique","many","none"],
            "affine_map":enc(point(blend)),"wrong_point_sum_shift":enc(shift),
            "grid":n,"rejects":len(errors),"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report", action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
