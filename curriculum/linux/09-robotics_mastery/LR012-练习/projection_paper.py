import argparse
import itertools
import json
from fractions import Fraction as F


def require(condition,label):
    if not condition:
        raise ValueError(label)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def comb(a,b,f=1):
    return tuple(x+f*y for x,y in zip(a,b))


def projection(value,origin,way,segment=False):
    scale=dot(way,way)
    require(scale!=0,"zero direction")
    tau=F(dot(comb(value,origin,-1),way),scale)
    t=max(0,min(1,tau)) if segment else tau
    return comb(origin,way,t),tau


def norm2(v):
    return dot(v,v)


def fmt(v):
    return [str(F(x)) for x in v]


def run():
    p,u,a=(5,1),(2,1),(1,2)
    proj,k=projection(p,(0,0),u)
    e=comb(p,proj,-1)
    require(proj==(F(22,5),F(11,5)) and e==(F(3,5),F(-6,5)),"line anchor")
    require(k==F(11,5) and dot(e,u)==0 and norm2(e)==F(9,5),"orthogonal")
    aff,ak=projection(p,a,u)
    seg,_=projection(p,a,u,True)
    require(aff==(F(19,5),F(17,5)) and ak==F(7,5) and seg==(3,3),"affine anchor")
    require(norm2(comb(p,aff,-1))==F(36,5) and norm2(comb(p,seg,-1))==8,"distances")
    wrong=tuple(dot(p,u)*x for x in u)
    require(wrong==(22,11) and dot(comb(p,wrong,-1),u)==-44,"unit assumption")
    g=0
    for x,y,scale in itertools.product(range(-5,6),range(-5,6),(-3,-1,1,4)):
        t=(x,y)
        got,_=projection(t,(0,0),tuple(scale*c for c in u))
        # Independently subtract the normal component along (-1,2).
        correction=F(-x+2*y,5)
        independent=(x+correction,y-2*correction)
        require(got==independent and projection(got,(0,0),u)[0]==got,"grid")
        g+=1
    try:
        projection(p,a,(0,0))
    except ValueError as exc:
        require(str(exc)=="zero direction","wrong rejection")
    else:
        raise ValueError("missing rejection")
    return {"coefficient":str(k),"projected":fmt(proj),"residual":fmt(e),
            "line_dist2":"9/5","affine":fmt(aff),"affine_dist2":"36/5",
            "segment":fmt(seg),"segment_dist2":"8","bad_unit":fmt(wrong),
            "grid":g,"rejects":1,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
