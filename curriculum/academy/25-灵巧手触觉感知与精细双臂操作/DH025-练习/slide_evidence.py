"""Fictional paper marks, not movement detection on equipment."""
import itertools
import json
import numpy as np

SIG=(-1,1,1,-1)  # object before, reference before, object after, reference after

def bounds(xs):
    weighted=[tuple(k*v for v in x) for k,x in zip(SIG,xs,strict=True)]
    return sum(min(x) for x in weighted),sum(max(x) for x in weighted)

def label(lo,hi,tau):
    if lo>tau: return 'positive'
    if hi< -tau: return 'negative'
    if lo>=-tau and hi<=tau: return 'within'
    return 'mixed'

def claim(samples,tau):
    return label(*bounds(samples),tau)

def exact(xs):
    return sum(a*b for a,b in zip(SIG,xs,strict=True))

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def main():
    intervals=tuple((a,b) for a in range(-1,2) for b in range(a,2))
    counts={}
    for s in itertools.product(intervals,repeat=4):
        vals=np.asarray(tuple(itertools.product(*s)),dtype=int)@np.asarray(SIG)
        lo,hi=bounds(s)
        check((lo,hi)==(int(vals.min()),int(vals.max())),'bounds')
        for t in (0,1,2):
            k=claim(s,t)
            votes={'positive' if v>t else 'negative' if v< -t else 'within' for v in vals}
            check(k==(next(iter(votes)) if len(votes)==1 else 'mixed'),'classification')
            counts[k]=counts.get(k,0)+1
    check(exact((2,0,9,7))==0,'common translation')
    check(exact((2,0,4,0))==2,'true relative change')
    check(label(2,2,2)=='within','threshold equality')
    check(label(2,3,2)=='mixed','threshold ambiguity')
    check(claim(((2,2),(0,0),(4,4),(0,0)),1)=='positive','positive witness')
    check(claim(((2,2),(0,0),(-1,-1),(0,0)),1)=='negative','negative witness')
    print(json.dumps({'interval_profiles':len(intervals)**4,'cases':3*len(intervals)**4,
                      'controls':6,'counts':counts},sort_keys=True))

if __name__=='__main__': main()
