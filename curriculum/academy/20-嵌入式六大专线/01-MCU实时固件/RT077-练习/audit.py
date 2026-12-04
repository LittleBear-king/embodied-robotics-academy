from fractions import Fraction
from itertools import product
from collections import Counter

def rate(x,n):
    return Fraction(x,n) if n else None

def scan(rows):
    n = k = kept = all_bad = 0
    strata = {'quiet':[0,0], 'busy':[0,0]}
    for s,b,r in rows:
        n += 1
        all_bad += b
        strata[s][0] += 1
        if r:
            kept += 1
            k += b
            strata[s][1] += 1
    return (rate(k,kept), rate(k,n), rate(k+n-kept,n),rate(all_bad,n),
            tuple(rate(r,t) for t,r in strata.values()))

def independent(rows):
    c = Counter(rows)
    nk = {(s,r):sum(c[s,b,r] for b in (0,1))
          for s,r in product(('quiet','busy'),(0,1))}
    group = tuple(rate(nk[s,1], nk[s,0]+nk[s,1]) for s in ('quiet','busy'))
    n = sum(nk.values())
    if not n:
        return None,None,None,None,group
    observed = sum(c[s,1,1] for s in ('quiet','busy'))
    hidden = sum(nk[s,0] for s in ('quiet','busy'))
    feasible = {Fraction(observed+i,n) for i in range(hidden+1)}
    truth = sum(c[s,1,r] for s,r in product(('quiet','busy'),(0,1)))
    return rate(observed,n-hidden),min(feasible),max(feasible),rate(truth,n),group

def check(rows,want=None):
    a,b = scan(rows),independent(rows)
    if a != b or (want is not None and a[:4] != want):
        raise RuntimeError((rows,a,b,want))
    if rows and not (a[1] <= a[3] <= a[2]):
        raise RuntimeError(('incompatible',rows,a))
    return a

def main():
    q0=('quiet',0,1)
    b1=('busy',1,1)
    lost0=('busy',0,0)
    lost1=('busy',1,0)
    F=Fraction
    cases = [
        ((), (None,None,None,None)),
        ((q0,b1), (F(1,2),F(1,2),F(1,2),F(1,2))),
        ((q0,)*6+(b1,)+(lost1,)*3, (F(1,7),F(1,10),F(2,5),F(2,5))),
        ((q0,)*6+(b1,)+(lost0,)*3, (F(1,7),F(1,10),F(2,5),F(1,10))),
        ((lost0,lost1), (None,F(0),F(1),F(1,2))),
        ((b1,lost0,lost0,lost0), (F(1),F(1,4),F(1),F(1,4))),
    ]
    for i,(rows,want) in enumerate(cases,1):
        print(i,check(rows,want))
    pool = tuple(product(('quiet','busy'),(0,1),(0,1)))
    count = 0
    for n in range(6):
        for rows in product(pool,repeat=n):
            a=check(rows)
            opposite=tuple((s, b if r else 1-b,r) for s,b,r in rows)
            o=check(opposite)
            if a[:3] != o[:3] or a[4] != o[4]:
                raise RuntimeError(('hidden label leaked',rows,a,o))
            count += 1
    print('exhaustive',count,'hidden-label flips')

if __name__ == '__main__':
    main()
