"""Offline fabricated worksheet: exact monotonic run tests."""
import json
from itertools import product
import numpy as np

def longest(xs):
    best = run = 0
    for x in xs:
        run = run+1 if x else 0
        best = max(best,run)
    return best

def bounds(xs):
    return longest(x==1 for x in xs),longest(x!=0 for x in xs)

def completions(xs):
    for bits in product((0,1),repeat=xs.count(-1)):
        it=iter(bits)
        yield tuple(next(it) if x==-1 else x for x in xs)

def window(xs,k):
    if len(xs)<k: return False
    a=np.asarray(xs,dtype=int)
    return bool(np.any(np.lib.stride_tricks.sliding_window_view(a,k).sum(axis=1)==k))

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def main():
    profiles=worlds=0
    dist=[0,0,0]
    k=3
    for xs in product((-1,0,1),repeat=6):
        lo,hi=bounds(xs)
        a,b=lo>=k,hi>=k
        ws=[window(w,k) for w in completions(xs)]
        check((a,b)==(all(ws),any(ws)),'sharp bounds')
        profiles+=1; worlds+=len(ws)
        dist[int(a)+int(b)]+=1
    check(bounds((1,1,1,0,0,0))==(3,3),'contiguous positive')
    check(bounds((1,0,1,0,1,0))==(1,1),'equal count failure')
    check(bounds((1,-1,1,0,0,0))==(1,3),'one missing splits certainty')
    check(bounds((0,-1,0,1,1,0))==(2,2),'missing but impossible')
    check(bounds((-1,)*6)==(0,6),'no recorded samples')
    check(bounds((1,1,0,1,1,1))==(3,3),'later run still qualifies')
    print(json.dumps({'profiles':profiles,'worlds':worlds,
                      'none_mixed_all':dist,'controls':6},sort_keys=True))

if __name__=='__main__': main()
