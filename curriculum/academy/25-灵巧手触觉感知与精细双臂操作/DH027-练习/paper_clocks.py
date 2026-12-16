"""Finite synthetic paper clocks; no hardware or system clock use."""
from fractions import Fraction as Q
from itertools import product
import json
import numpy as np

def band(anchors,k):
    ws=(1-Q(k,4),Q(k,4))
    weighted=[tuple(x*w for x in interval) for w,interval in zip(ws,anchors,strict=True)]
    return sum(min(x) for x in weighted),sum(max(x) for x in weighted)

def order(a,b):
    if a[1]<b[0]: return 'before'
    if b[1]<a[0]: return 'after'
    if a[0]==a[1]==b[0]==b[1]: return 'equal'
    return 'undetermined'

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def main():
    left=tuple((a,b) for a in range(-2,2) for b in range(a,2))
    right=tuple((a,b) for a in range(3,7) for b in range(a,7))
    n=0
    for a,b,k in product(left,right,range(-2,7)):
        lo,hi=band((a,b),k)
        y=np.array(list(product(a,b)),dtype=float) @ np.array([(4-k)/4,k/4])
        check((float(lo),float(hi))==(float(y.min()),float(y.max())),'corners')
        for j in range(-5,11):
            outcomes={'before' if z<j else 'after' if z>j else 'equal' for z in y}
            check(order((lo,hi),(j,j))==(next(iter(outcomes)) if len(outcomes)==1 else 'undetermined'),
                  'order from possible worlds')
        n+=1
    a=((10,11),(14,16))
    check(band(a,0)==(10,11) and band(a,4)==(14,16),'frozen anchor labels')
    check(band(a,2)==(12,Q(27,2)),'midpoint')
    check(band(a,6)==(Q(31,2),19),'extrapolation')
    check(order((12,13),(13,14))=='undetermined','touching not strict')
    check(order((12,13),(14,15))=='before','strict before')
    check(order((13,13),(13,13))=='equal','singleton equal')
    print(json.dumps({'profiles':n,'comparisons':16*n,'controls':6},sort_keys=True))

if __name__=='__main__': main()
