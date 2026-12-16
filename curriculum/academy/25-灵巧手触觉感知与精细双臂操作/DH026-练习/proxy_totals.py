"""Paper tally with unobserved conversion coefficients; no pressure hardware."""
from itertools import product
from fractions import Fraction as Q
import json
import numpy as np

W=((Q(1,2),Q(3,2)),(Q(1),Q(2)))

def band(d,weights=W):
    parts=[tuple(k*v for v in b) for k,b in zip(d,weights,strict=True)]
    return sum(min(p) for p in parts),sum(max(p) for p in parts)

def label(lo,hi):
    if lo>0: return 'higher'
    if hi<0: return 'lower'
    if lo==hi==0: return 'equal'
    return 'unresolved'

def check(flag,msg):
    if not flag: raise RuntimeError(msg)

def main():
    endpoints=np.array(list(product(*W)),dtype=float)
    counts={}
    for a,b,c,d in product(range(5),repeat=4):
        delta=(a-c,b-d)
        lo,hi=band(delta)
        samples=endpoints@delta
        check((float(lo),float(hi))==(float(samples.min()),float(samples.max())),'exact bounds')
        name=label(lo,hi)
        counts[name]=counts.get(name,0)+1
    check(band((3,-2))==(Q(-5,2),Q(5,2)),'opposite hidden order')
    check(band((1,0))==(Q(1,2),Q(3,2)),'single increment')
    check(band((0,0))==(0,0),'shared coefficients cancel')
    check(band((2,-1))==(-1,2),'positive proxy not guarantee')
    check(band((4,-1))==(0,5),'equality remains possible')
    check(band((1,-1),((Q(1),Q(1)),(Q(1),Q(1))))==(0,0),'same units special case')
    print(json.dumps({'profiles':625,'controls':6,'counts':counts},sort_keys=True))

if __name__=='__main__': main()
