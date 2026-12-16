"""Synthetic recurrence, no actuator and no physical calibration."""
from fractions import Fraction as F
from itertools import product
import numpy as np

def exact(values,b,initial):
    values=tuple(map(F,values)); b=F(b); initial=F(initial)
    if b<0 or (values and abs(initial-values[0])>b):
        raise ValueError("infeasible paper initial state")
    acc=initial
    result=[]
    for u in values:
        acc=min(max(acc,u-b),u+b)
        result.append(acc)
    return tuple(result)

def numerical(values,b,initial):
    x=np.asarray(values,float); w=float(b); acc=float(initial)
    result=[]
    for u in x:
        acc=float(np.clip(acc,u-w,u+w))
        result.append(acc)
    return tuple(result)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def report(u,y,loads,k):
    if len(u)!=len(y) or len(u)!=len(loads) or k<=0:
        raise ValueError("paper observation requires matched rows and positive scale")
    return tuple(p-F(n,k) for p,n in zip(y,loads))

def main():
    z=(0,1,2,3,2,1,0,-1,-2,-1,0,1,2)
    expected=(0,0,1,2,2,2,1,0,-1,-1,-1,0,1)
    check(exact(z,1,0)==expected,"manual loop")
    check(exact((0,3,0),1,0)[-1]==1 and exact((0,-3,0),1,0)[-1]==-1,"same input opposite history")
    check(exact((0,3,0),1,0)[-1]==exact(tuple(range(4))+tuple(range(2,-1,-1)),1,0)[-1],"stage refinement")
    check(exact(z,0,0)==z,"zero width")
    try:
        exact((0,1),1,2)
    except ValueError:
        pass
    else:
        raise RuntimeError("bad initial state")
    check(report((0,0),(1,-1),(0,2),2)==(1,-2),"load-offset not same as play state")
    count=0
    for path in product((-2,-1,0,1,2),repeat=4):
        u=(0,)+path
        for b in (0,F(1,2),1):
            y=exact(u,b,0)
            check(np.allclose(y,numerical(u,b,0),rtol=0,atol=1e-13),"finite crosscheck")
            check(all(abs(a-c)<=b for a,c in zip(u,y)),"band invariant")
            count+=1
    print(f"{count} finite histories; 6 hand-authored controls; paper recurrence only")
if __name__=="__main__":
    main()
