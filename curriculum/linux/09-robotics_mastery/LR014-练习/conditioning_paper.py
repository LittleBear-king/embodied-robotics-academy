import argparse
import itertools
import json
from fractions import Fraction as F


def require(ok,label):
    if not ok:
        raise ValueError(label)


def inv(e):
    require(e!=0,"singular")
    return ((1+1/e,-1/e),(-1/e,1/e))


def apply(rows,v):
    return tuple(sum(a*b for a,b in zip(row,v)) for row in rows)


def norm(v):
    return max(map(abs,v))


def opnorm(a):
    return max(sum(map(abs,row)) for row in a)


def run():
    e=F(1,1000)
    a=((1,1),(1,1+e))
    b=(2,2+e)
    x=(1,1)
    altered=(2,2+2*e)
    wrong=apply(inv(e),altered)
    require(apply(a,x)==b and wrong==(0,2) and apply(a,wrong)==altered,"exact solve")
    residual=tuple(u-v for u,v in zip(b,apply(a,wrong)))
    ca=opnorm(a)*opnorm(inv(e))
    require(ca==(2+e)**2/e and residual==(0,-e),"independent condition")
    relative_residual=norm(residual)/norm(b)
    error=norm(tuple(v-u for u,v in zip(x,wrong)))/norm(x)
    require(relative_residual==F(1,2001) and error==1,"residual not accuracy")
    grid=0
    for k,u,v in itertools.product(range(7),range(-3,4),range(-3,4)):
        delta=F(1,10**k)
        paper_a=((1,1),(1,1+delta))
        rhs=(2+u*delta,2+delta+v*delta)
        solved=apply(inv(delta),rhs)
        independent=(1+u*delta-(v-u),1+(v-u))
        require(solved==independent and apply(paper_a,solved)==rhs,"elimination grid")
        grid+=1
    s=F(10**6)
    scaled=tuple(tuple(s*z for z in row) for row in a)
    scaled_inv=tuple(tuple(z/s for z in row) for row in inv(e))
    require(opnorm(scaled)*opnorm(scaled_inv)==ca,"scale invariance")
    tiny=F(1,2**54)
    require(float(1+tiny)==1.0 and (1+tiny)!=1,"floating collapse")
    try:
        inv(F(0))
    except ValueError as exc:
        require(str(exc)=="singular","wrong rejection")
    else:
        raise ValueError("missing rejection")
    return {"epsilon":str(e),"solution":[1,1],"altered_solution":[str(v) for v in wrong],
            "condition_inf":str(ca),"relative_forward_error":str(error),
            "relative_residual":str(relative_residual),"grid":grid,"rejects":1,
            "floating_collapse":True,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
