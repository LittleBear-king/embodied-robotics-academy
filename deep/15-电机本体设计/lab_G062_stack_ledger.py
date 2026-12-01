"""Toy lamination stack accounting only; no fabrication dimensions or process."""
from fractions import Fraction as F
from itertools import product

N=6
T=(F(9,10),F(11,10))
GAP=(F(1,4),F(1,2))        # total in-core contribution, not per layer
END=(F(1,5),F(2,5))        # total outside core
WIDTH=F(2)

def state(sheets,g,e):
    metal=sum(sheets)
    core=metal+g
    outer=core+e
    k=metal/core
    eff=WIDTH*core*k
    assert eff==WIDTH*metal
    return metal,core,outer,k,eff

def limits(rows):
    return [(min(c),max(c)) for c in zip(*rows)]

def main():
    corners=[state(xs,g,e) for xs in product(T,repeat=N) for g,e in product(GAP,END)]
    lo,hi=(N*x for x in T)
    predicted=[
        (lo,hi),(lo+GAP[0],hi+GAP[1]),(lo+GAP[0]+END[0],hi+GAP[1]+END[1]),
        (lo/(lo+GAP[1]),hi/(hi+GAP[0])),(WIDTH*lo,WIDTH*hi)
    ]
    assert limits(corners)==predicted
    a=state([F(1)]*6,F(1,4),F(2,5))
    b=state([F(1)]*5+[F(9,10)],F(7,20),F(2,5))
    assert a[1:3]==b[1:3] and a[3:]!=b[3:]
    wrong=WIDTH*a[2]*a[3]
    assert wrong>a[4]
    # If deviations are a common lot shift, total deviation is N times the shift.
    plus=state([T[1]]*N,GAP[0],END[0])
    one=state([T[1]]+[F(1)]*(N-1),GAP[0],END[0])
    assert plus[0]-N==N*(one[0]-N)
    print('PASS: exact endpoint ledger, stack/effective-area closure, same length ambiguity')
    print('synthetic ranges metal/core/envelope/factor/area:',*predicted)
    print('No real thickness, stack pressure, capacity, tolerance or production release.')

if __name__=='__main__':
    main()
