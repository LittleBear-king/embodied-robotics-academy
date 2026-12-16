"""Synthetic touch evidence with declared finite gap and bias domains."""
from itertools import combinations_with_replacement,product
import numpy as np

def gap_bounds(proxy,bias,verified=False):
    r0,r1=proxy; b0,b1=bias
    if r0>r1 or b0>b1:
        raise ValueError("reversed paper range")
    lo,hi=max(0,r0-b1),min(4,r1-b0)
    if verified:
        hi=min(hi,0)
    return tuple(range(lo,hi+1))

def vector_worlds(proxy,bias,verified=False):
    gaps=np.arange(5,dtype=int)[:,None]
    biases=np.arange(bias[0],bias[1]+1,dtype=int)[None,:]
    r=gaps+biases
    accept=(proxy[0]<=r)&(r<=proxy[1])
    if verified:
        accept=accept&(gaps==0)
    return tuple(np.flatnonzero(accept.any(axis=1)).tolist())

def conclusion(states):
    if not states:
        return "contradiction"
    if states==(0,):
        return "touch-only-under-contract"
    if 0 not in states:
        return "separated"
    return "unresolved"

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    cases=(
        ((0,0),(0,0),False,(0,)),
        ((0,0),(-1,1),False,(0,1)),
        ((0,0),(-1,1),True,(0,)),
        ((2,2),(-1,1),False,(1,2,3)),
        ((2,2),(-1,1),True,()),
        ((-2,-1),(0,0),False,()),
        ((0,1),(0,0),False,(0,1)),
    )
    for p,b,w,expected in cases:
        check(gap_bounds(p,b,w)==vector_worlds(p,b,w)==expected,(p,b,w))
    check(conclusion(())=="contradiction" and conclusion((0,1))=="unresolved","empty vs unresolved")
    check(conclusion((0,))=="touch-only-under-contract" and conclusion((1,2))=="separated","certainty labels")
    count=0
    for p,b,w in product(combinations_with_replacement(range(-2,7),2),
                         combinations_with_replacement(range(-2,3),2),(False,True)):
        check(gap_bounds(p,b,w)==vector_worlds(p,b,w),(p,b,w))
        count+=1
    print(f"{count} finite evidence contracts; 7 worked cases and label controls; synthetic only")
if __name__=="__main__":
    main()
