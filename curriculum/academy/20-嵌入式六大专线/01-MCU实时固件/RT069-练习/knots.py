"""Fictitious monotone curves; no sensor, calibrator, device or data source."""
from bisect import bisect_left
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement, product
import sys


def inspect(xs,ys,cuts):
    return (len(xs)>=2 and len(xs)==len(ys)
            and all(a<b for a,b in zip(xs,xs[1:]))
            and all(a<=b for a,b in zip(ys,ys[1:]))
            and all(0<=i<len(xs)-1 for i in cuts))


def sample(xs,ys,cuts,x):
    if not inspect(xs,ys,cuts):
        return "invalid-table",None
    j=bisect_left(xs,x)
    if j<len(xs) and xs[j]==x:
        return "knot",F(ys[j])
    if j in (0,len(xs)):
        return "outside",None
    i=j-1
    if i in cuts:
        return "gap",None
    slope=F(ys[j]-ys[i],xs[j]-xs[i])
    return "inside",ys[i]+slope*(x-xs[i])


def oracle(xs,ys,cuts,x):
    if (len(xs)!=len(ys) or len(xs)<2 or sorted(set(xs))!=list(xs)
            or sorted(ys)!=list(ys) or not set(cuts)<=set(range(len(xs)-1))):
        return "invalid-table",None
    candidates=dict(zip(xs,ys))
    if x in candidates:
        return "knot",F(candidates[x])
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        if a<x<b:
            if i in cuts:
                return "gap",None
            return "inside",(ys[i]*(b-x)+ys[i+1]*(x-a))/(b-a)
    return "outside",None


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    xs=(0,2,5,9)
    ys=(0,4,4,12)
    samples=[
        (xs,ys,(),F(1),("inside",F(2))),
        (xs,ys,(),F(7,2),("inside",F(4))),
        (xs,ys,(),F(7),("inside",F(8))),
        (xs,ys,(2,),F(7),("gap",None)),
        (xs,ys,(2,),F(9),("knot",F(12))),
        (xs,ys,(),F(-1),("outside",None)),
        ((0,0),(0,4),(),F(0),("invalid-table",None)),
        ((0,1),(4,0),(),F(0),("invalid-table",None)),
    ]
    for px,py,pc,x,want in samples:
        check(sample(px,py,pc,x),want)
        check(oracle(px,py,pc,x),want)
    n=0
    for px,py,mask in product(combinations(range(-2,5),3),
                              combinations_with_replacement(range(-1,4),3),range(4)):
        pc=tuple(i for i in range(2) if mask&(1<<i))
        known=[]
        for t in range(-8,19):
            x=F(t,4)
            r=sample(px,py,pc,x)
            check(r,oracle(px,py,pc,x))
            if r[1] is not None:
                known.append(r[1])
            n+=1
        check(known,sorted(known))
    print(f"{len(samples)} anchors; {n} exact independent queries")
    if "report" in sys.argv:
        for _,_,_,x,w in samples:
            print(x,*w)


if __name__=="__main__":
    main()
