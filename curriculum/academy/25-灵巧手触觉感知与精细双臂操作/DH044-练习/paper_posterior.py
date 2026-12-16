from fractions import Fraction as F
from itertools import product
import numpy as np


def update(prior,p,h,mode):
    if mode=="copy" and len(set(h))>1:
        return F(0),None
    if mode=="copy":
        h=h[:1]
    w=[]
    for a,x in zip(prior,p):
        for bit in h:
            a*=x if bit else 1-x
        w.append(a)
    z=sum(w)
    return z,tuple(v/z for v in w) if z else None


def table(prior,p,h,mode):
    prior=np.asarray(prior,dtype=float)
    p=np.asarray(p,dtype=float)
    patterns=list(product((0,1),repeat=len(h)))
    w=np.zeros((3,len(patterns)))
    for j,pattern in enumerate(patterns):
        if mode=="copy" and len(set(pattern))>1:
            continue
        active=pattern[:1] if mode=="copy" else pattern
        draws=np.asarray(active,dtype=bool)
        likelihood=np.where(draws[None,:],p[:,None],1-p[:,None]).prod(axis=1)
        w[:,j]=prior*likelihood
    if not np.allclose(w.sum(axis=1),prior,rtol=0,atol=2e-14):
        raise RuntimeError("joint table row total")
    col=w[:,patterns.index(h)]
    z=col.sum()
    return z,col/z if z else None


def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)


def action(p):
    if p is None:
        return ()
    risk=min(1-max(p),F(1,3))
    return tuple([i for i,v in enumerate(p) if 1-v==risk]+
                 (["wait"] if F(1,3)==risk else []))


def main():
    uniform=(F(1,3),)*3
    priors=(uniform,(F(1,2),F(1,4),F(1,4)),(F(0),F(1,2),F(1,2)))
    levels=tuple(F(k,4) for k in range(5))
    count=0
    for prior in priors:
        for p in product(levels,repeat=3):
            for mode in ("independent","copy"):
                for n in (1,2,3):
                    for h in product((0,1),repeat=n):
                        a,b=update(prior,p,h,mode)
                        c,d=table(prior,p,h,mode)
                        need(np.isclose(float(a),c,rtol=0,atol=2e-14),(prior,p,h,mode))
                        need((b is None)==(d is None),"zero event")
                        if b is not None:
                            need(np.allclose([float(x) for x in b],d,rtol=0,atol=2e-14),h)
                        count+=1
    p=(F(3,4),F(1,2),F(1,4))
    one=update(uniform,p,(1,),"independent")[1]
    two=update(uniform,p,(1,1),"independent")[1]
    three=update(uniform,p,(1,1,1),"independent")[1]
    need(one==(F(1,2),F(1,3),F(1,6)),"single reading")
    need(update(uniform,p,(1,1),"copy")[1]==one,"copy")
    need(two==(F(9,14),F(4,14),F(1,14)),"independent")
    need(update(uniform,p,(1,0),"independent")[1]==(F(3,10),F(2,5),F(3,10)),"mixed")
    need(update(uniform,p,(1,0),"copy")[1] is None,"copy conflict")
    need(action(one)==("wait",) and action(two)==("wait",) and action(three)==(0,),"decision")
    need(action((F(2,3),F(1,6),F(1,6)))==(0,"wait"),"tie")
    need(update(uniform,p,(),"independent")[1]==uniform,"missing")
    print(f"paper only: {count} finite evidence combinations and 8 fixed controls")
    print("exact update and NumPy joint table agree")


if __name__ == "__main__":
    main()
