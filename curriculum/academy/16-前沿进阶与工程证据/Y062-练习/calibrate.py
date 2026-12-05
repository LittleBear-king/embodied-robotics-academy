"""Synthetic scores and exhaustive paper worlds only."""
from fractions import Fraction as Q
from itertools import product

def must(ok, info):
    if not ok:
        raise RuntimeError(info)

def rank(n, alpha):
    r = (n+1)*(1-alpha)
    return -(-r.numerator // r.denominator)

def threshold(scores, alpha):
    k = rank(len(scores), alpha)
    return sorted(scores)[k-1] if k <= len(scores) else None

def covers(q,s):
    return q is None or s <= q

def direct(cal, s, alpha):
    # Exact empirical tail on calibration values plus the candidate.
    p = Q(1+sum(v >= s for v in cal), len(cal)+1)
    return p > alpha

def main():
    groups = ((0,0,0,0),(1,),(2,),(3,),(6,))
    rows = tuple(v for g in groups for v in g)
    roots = tuple(max(g) for g in groups)
    alpha = Q(1,3)
    must(threshold(rows,alpha)==2 and threshold(roots,alpha)==3,'witness')
    must(threshold(roots,Q(1,10)) is None,'no finite quantile')
    must((covers(2,3),covers(3,3))==(False,True),'equality')
    point_cases = world_cases = 0
    for n in range(1,6):
        for world in product(range(3),repeat=n+1):
            for a in (Q(1,10),Q(1,4),Q(1,3),Q(1,2),Q(3,4)):
                flags=[]
                for i,s in enumerate(world):
                    cal=world[:i]+world[i+1:]
                    result=covers(threshold(cal,a),s)
                    must(result==direct(cal,s,a),(world,a,i))
                    flags.append(result)
                    point_cases+=1
                must(Q(sum(flags),n+1)>=1-a,(world,a))
                world_cases+=1
    must((point_cases,world_cases)==(30060,5445),(point_cases,world_cases))
    print('row n=8 k=6 q=2; source n=5 k=4 q=3 at alpha=1/3')
    print('source alpha=1/10: unbounded; boundary score 3 belongs at q=3')
    print('point cases=30060; uniformly held-out world checks=5445')

if __name__ == '__main__':
    main()
