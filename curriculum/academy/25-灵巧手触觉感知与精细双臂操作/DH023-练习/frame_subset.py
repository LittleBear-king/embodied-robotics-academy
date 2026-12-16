"""Paper-only marker and frozen-frame selection with repeatable exact gates."""
from itertools import combinations,product
import json
import numpy as np

PTS=((0,0),(2,0),(0,2),(2,2),(1,1),(0,0))
VIEW=('a','b','a','b','a','b')
EPOCH=('x','x','x','x','x','y')

def scalar(t):
    (x,y),(u,v),(p,q)=t
    return (u-x)*(q-y)-(v-y)*(p-x)

def reserve(ids):
    return min(abs(scalar(tuple(PTS[i] for i in s))) for s in combinations(ids,3))

def library(ids):
    return round(min(abs(np.linalg.det(np.c_[np.ones(3),np.array([PTS[i] for i in s])]))
                     for s in combinations(ids,3)))

def check(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    xs=list(combinations(range(6),4))
    result={}
    for ids in xs:
        e=reserve(ids)
        check(e==library(ids),'exact vs library')
        good=len({EPOCH[i] for i in ids})==1 and len({VIEW[i] for i in ids})==2
        if good: result[ids]=e
    best=max(result,key=result.get)
    check(best==(0,1,2,3) and result[best]==4,'unique optimum')
    check(reserve((0,1,3,4))==0,'center collinear reserve')
    check(reserve((0,1,2,5))==0,'duplicate cannot rescue')
    check(len(xs)==15 and len(result)==5,'universe')
    a=(0,1,2,3)
    check(reserve(a)==reserve(a[::-1]),'permutation')
    check({EPOCH[i] for i in (1,2,3,5)}=={'x','y'} and reserve((1,2,3,5))==4,'good math wrong epoch')
    for t in product(range(-2,3),repeat=2):
        before=tuple(PTS[i] for i in a[:3])
        after=tuple((x+t[0],y+t[1]) for x,y in before)
        check(scalar(before)==scalar(after),'translation invariance')
    print(json.dumps({'subsets':15,'eligible':5,'best':[0,1,2,3],'reserve':4,'controls':6,
                      'translations':25},sort_keys=True))

if __name__=='__main__': main()
