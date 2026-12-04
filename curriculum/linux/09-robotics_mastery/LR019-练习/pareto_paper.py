import argparse
import itertools
import json
from fractions import Fraction as F


def require(condition,label):
    if not condition:
        raise ValueError(label)


def dominates(a,b):
    return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))


def filter_scope(records):
    ids=[r[0] for r in records]
    require(len(set(ids))==len(ids),"duplicate identity")
    return [(key,cost) for key,cost,feasible in records if feasible]


def front(data):
    return {k for k,a in data if not any(dominates(b,a) for _,b in data)}


def scan(data):
    items=sorted({v for _,v in data})
    best_y=None
    survivor=set()
    for x,y in items:
        if best_y is None or y<best_y:
            survivor.add((x,y))
            best_y=y
    return {k for k,v in data if v in survivor}


def weighted(data,w):
    require(0<=w<=1,"invalid weight")
    scores=[(w*x+(1-w)*y,k) for k,(x,y) in data]
    best=min(v for v,k in scores)
    return {k for v,k in scores if v==best}


def with_cap(data,cap):
    sub=[(y,x,k) for k,(x,y) in data if x<=cap]
    if not sub:
        return []
    best=min((y,x) for y,x,_ in sub)
    return sorted(k for y,x,k in sub if (y,x)==best)


def run():
    records=(("A",(0,4),True),("B",(2,3),True),("B2",(2,3),True),
             ("C",(4,0),True),("D",(3,4),True),("E",(1,1),False))
    allowed=filter_scope(records)
    expected={"A","B","B2","C"}
    require(front(allowed)==scan(allowed)==expected,"Pareto anchor")
    require("B" not in front([(k,c) for k,c,_ in records]),"bad gate witness")
    visited=set()
    for i in range(101):
        visited |= weighted(allowed,F(i,100))
    require(visited=={"A","C"} and weighted(allowed,F(1,2))=={"A","C"},"weighted sweep")
    # B <= A yields w <= 1/3; B <= C yields w >= 3/5.
    bound=(F(1,3),F(3,5))
    require(bound[0]<bound[1],"unsupported proof")
    caps=[with_cap(allowed,z) for z in (-1,0,1,2,3,4)]
    require(caps==[[],["A"],["A"],["B","B2"],["B","B2"],["C"]],"epsilon constraints")
    grid=0
    points=list(itertools.product(range(3),repeat=2))
    for flags in itertools.product((False,True),repeat=len(points)):
        data=[(str(i),p) for i,(p,t) in enumerate(zip(points,flags)) if t]
        require(front(data)==scan(data),"independent sweep")
        grid+=1
    rejects=0
    for action,tag in (
        (lambda: filter_scope(records+records[:1]),"duplicate identity"),
        (lambda: weighted(allowed,F(-1,10)),"invalid weight"),
    ):
        try:
            action()
        except ValueError as exc:
            require(str(exc)==tag,"wrong rejection")
            rejects+=1
        else:
            raise ValueError("missing rejection")
    return {"front":sorted(expected),"weighted":sorted(visited),"at_half":sorted(weighted(allowed,F(1,2))),
            "cap_results":caps,"unsupported_bounds":[str(v) for v in bound],
            "subsets":grid,"weights":101,"rejects":rejects,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
