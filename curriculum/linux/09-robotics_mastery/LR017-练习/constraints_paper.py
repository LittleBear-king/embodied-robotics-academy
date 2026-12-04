import argparse
import itertools
import json
from fractions import Fraction as F


def require(ok,label):
    if not ok:
        raise ValueError(label)


def loss(q):
    x,y=q
    return (x-4)**2+(y-3)**2


def ok(q,cap=None):
    x,y=q
    return x>=0 and y>=0 and x+y<=4 and (cap is None or x<=cap)


def on_budget(x):
    return x,4-x


def edge_solution(cap):
    require(cap>=0,"empty cap")
    return on_budget(min(F(5,2),cap))


def sqdist(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def enc(a):
    return [str(v) for v in a]


def run():
    p=edge_solution(4); cap=edge_solution(2)
    require(p==(F(5,2),F(3,2)) and loss(p)==F(9,2),"paper optimum")
    require(cap==(2,2) and loss(cap)==5,"binding cap")
    radial=(F(16,7),F(12,7))
    require(ok(radial) and loss(radial)==F(225,49)>loss(p),"ray counterexample")
    soft=(3,2)
    require(not ok(soft) and loss(soft)+(sum(soft)-4)**2==3,"soft not feasible")
    seen=plain=limited=0
    scores=[]; capped=[]; softscores=[]
    for i,j in itertools.product(range(-2,11),repeat=2):
        q=(F(i,2),F(j,2)); s=sum(q)
        seen+=1
        if ok(q):
            require(loss(q)-loss(p)==sqdist(q,p)+3*(4-s),"normal certificate")
            plain+=1
            scores.append(loss(q))
        if ok(q,2):
            require(loss(q)-loss(cap)==sqdist(q,cap)+2*(4-s)+2*(2-q[0]),
                    "capped certificate")
            limited+=1
            capped.append(loss(q))
        if min(q)>=0:
            softscores.append(loss(q)+max(s-4,0)**2)
    require(min(scores)==loss(p) and min(capped)==loss(cap) and min(softscores)==3,"grid")
    require(3+2>4,"empty lower bounds")
    try:
        edge_solution(-1)
    except ValueError as exc:
        require(str(exc)=="empty cap","wrong rejection")
    else:
        raise ValueError("missing rejection")
    return {"unconstrained":[4,3],"hard_budget":enc(p),"hard_loss":str(loss(p)),
            "tight_cap":enc(cap),"cap_loss":str(loss(cap)),
            "ray_loss":str(loss(radial)),"soft":enc(soft),"soft_score":"3",
            "soft_overage":"1","grid":seen,"feasible":[plain,limited],
            "empty_example":True,"rejects":1,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
