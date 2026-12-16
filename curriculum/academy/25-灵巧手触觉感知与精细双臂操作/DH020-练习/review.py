"""Offline acceptance of fictional worksheet results, never a robot."""
from fractions import Fraction
from itertools import product
import json
import numpy as np

M = (
    ('plain',(1,1,1,0),(1,1,1,1)),
    ('mirror',(1,0),(0,1)),
    ('occluded',(1,0),(1,0)),
)

def exact(a,b):
    a,b=tuple(a),tuple(b)
    p=tuple(zip(a,b,strict=True))
    return (sum(a),sum(b),sum(x==0 and y==1 for x,y in p),
            sum(x==1 and y==0 for x,y in p))

def numeric(a,b):
    x,y=np.asarray(a),np.asarray(b)
    hist=np.bincount(2*x+y,minlength=4)
    return (int(hist[2]+hist[3]),int(hist[1]+hist[3]),int(hist[1]),int(hist[2]))

def check(cond,label):
    if not cond:
        raise RuntimeError(label)

def verdict(rows):
    outcomes={}
    for key,a,b in rows:
        s,t,g,l=exact(a,b)
        lower=Fraction(t,len(b))
        floor={'plain':Fraction(3,4),'mirror':Fraction(1,2),'occluded':Fraction(1,2)}[key]
        outcomes[key]=(lower>=floor and l==0)
    return outcomes

def main():
    n=0
    for a in product((0,1),repeat=4):
        for b in product((0,1),repeat=4):
            e=exact(a,b)
            check(e==numeric(a,b),'paired table')
            check(e[1]-e[0]==e[2]-e[3],'net identity')
            n+=1
    scores=[exact(a,b) for _,a,b in M]
    check(scores==[(3,4,1,0),(1,1,1,1),(1,1,0,0)],'named rows')
    check(sum(t-s for s,t,_,_ in scores)==1,'aggregate improvement')
    check(verdict(M)=={'plain':True,'mirror':False,'occluded':True},'gate fails despite improvement')
    check(exact((1,0),(1,0))[:2]==exact((1,0),(0,1))[:2],'equal marginals')
    check(exact((1,0),(1,0))[3]!=exact((1,0),(0,1))[3],'hidden loss')
    check(verdict((('mirror',(1,0),(1,1)),))=={'mirror':True},'repair witness')
    print(json.dumps({'profiles':n,'controls':6,'scores':scores,'by_stratum':verdict(M)},sort_keys=True))

if __name__=='__main__': main()
