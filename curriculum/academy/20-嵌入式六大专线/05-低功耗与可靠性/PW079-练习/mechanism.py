"""Paper scaling of positive synthetic marker times; no device input."""
from fractions import Fraction as F
from itertools import product

def assess(rows):
    if any(a not in ('A','B','?') or b not in ('A','B','?') or s<=0 or u<=0
           for a,b,s,u in rows):
        return 'unknown',None
    if any(a!='?' and b!='?' and a!=b for a,b,s,u in rows):
        return 'mixed-label',None
    if len(rows)<2 or any(a=='?' or b=='?' for a,b,s,u in rows):
        return 'unknown',None
    if len({a for a,b,s,u in rows})!=1:
        return 'separate',None
    vals={F(u,s) for a,b,s,u in rows}
    f=next(iter(vals))
    return ('compatible',f) if len(vals)==1 else ('incompatible',None)

def oracle(rows):
    if not all(a in 'AB?' and b in 'AB?' and s in (1,2,3,4) and u in (1,2,3,4)
               for a,b,s,u in rows):
        return 'unknown',None
    if {tuple(sorted((a,b))) for a,b,s,u in rows} & {('A','B')}:
        return 'mixed-label',None
    if len(rows)<2 or '?' in {z for a,b,s,u in rows for z in (a,b)}:
        return 'unknown',None
    if 'A' in [a for a,b,s,u in rows] and 'B' in [a for a,b,s,u in rows]:
        return 'separate',None
    a,b,s,u=rows[0]
    if any(u*si!=ui*s for ai,bi,si,ui in rows):
        return 'incompatible',None
    return 'compatible',F(u,s)

def main():
    a=('A','A',1,2); b=('A','A',2,4)
    cases=[
        ((),('unknown',None)),
        ((a,),('unknown',None)),
        ((a,b),('compatible',F(2))),
        ((a,('A','A',2,3)),('incompatible',None)),
        ((a,('A','B',2,4)),('mixed-label',None)),
        ((a,('A','?',2,4)),('unknown',None)),
        ((a,('B','B',2,4)),('separate',None)),
        ((a,('A','A',0,4)),('unknown',None)),
    ]
    for rows,want in cases:
        if assess(rows)!=want or oracle(rows)!=want:
            raise RuntimeError(rows)
    pool=tuple(product('AB?','AB?',range(1,5),range(1,5)))
    count=0
    for rows in product(pool,repeat=2):
        if assess(rows)!=oracle(rows):
            raise RuntimeError(rows)
        count+=1
    print(f'anchors={len(cases)} pairs={count} no_io=true')
if __name__=='__main__':
    main()
