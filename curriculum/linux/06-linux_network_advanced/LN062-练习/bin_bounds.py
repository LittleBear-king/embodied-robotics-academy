"""Nonnegative synthetic integers only; no observation I/O, clocks or devices."""
from bisect import bisect_left
from itertools import product

EDGES=(2,5,10)
A=(2,3,3,8)
B=(0,5,5,10)

def histogram(values, edges=EDGES):
    n=[0]*(len(edges)+1)
    for v in values:
        if type(v) is not int or v<0:
            raise ValueError('nonnegative integer contract')
        n[bisect_left(edges,v)]+=1
    return tuple(n)

def threshold(counts, edges, value, missing):
    lower=upper=0
    for i,n in enumerate(counts):
        lo=edges[i-1]+1 if i else 0
        hi=edges[i] if i<len(edges) else None
        if hi is not None and hi<=value: lower+=n
        if lo<=value: upper+=n
    return lower,upper+(missing if value>=0 else 0)

def exact_rank(values, p, q):
    if not values: return 'UNKNOWN'
    return sorted(values)[(len(values)*p+q-1)//q-1]

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    ab=histogram(A)
    fixed=[
        ('same histogram',histogram(B),ab),
        ('boundary',histogram((0,2,3,5,6,10,11)),(2,2,2,1)),
        ('p75 differs',(exact_rank(A,3,4),exact_rank(B,3,4)),(3,5)),
        ('actual threshold differs',(sum(v<=4 for v in A),sum(v<=4 for v in B)),(3,1)),
        ('interior',threshold(ab,EDGES,4,0),(1,3)),
        ('boundary gives exact',threshold(ab,EDGES,5,0),(3,3)),
        ('missing widens',threshold(ab,EDGES,4,2),(1,5)),
        ('negative threshold',threshold(ab,EDGES,-1,2),(0,0)),
        ('empty rank',exact_rank((),3,4),'UNKNOWN'),
    ]
    for c in fixed: check(*c)
    checks=0
    bounds=(1,3)
    for counts in product(range(3),repeat=3):
        for q,m in product(range(-1,6),range(3)):
            options=((0,1),(2,3),(4,5))
            domains=[opts for n,opts in zip(counts,options) for _ in range(n)]+[tuple(range(7))]*m
            # Last bucket's domain includes a point above any finite test q.
            domains=[tuple(range(4,7)) if d==(4,5) else d for d in domains]
            answers=[sum(v<=q for v in sample) for sample in product(*domains)]
            check((counts,q,m),threshold(counts,bounds,q,m),(min(answers),max(answers)))
            checks+=1
    print('LN062 synthetic histogram bins')
    print(f'fixed={len(fixed)} threshold_grid={checks}')
    print('same bins 1/2/1/0; exact P75 3 vs 5; exact <=4 counts 3 vs 1')
    print('bins alone bound <=4 to [1,3]; with 2 missing => [1,5]')

if __name__=='__main__': main()
