from fractions import Fraction as F
from itertools import product

def review(a,b,c,limit):
    ka,xa,ya=a
    kb,xb,yb=b
    kc,xc,yc=c
    if ka==kb or xa==xb or limit<0:
        return ('INVALID',None)
    if kc in (ka,kb) or xc in (xa,xb):
        return ('NOT_HELD_OUT',None)
    if not min(xa,xb)<xc<max(xa,xb):
        return ('OUTSIDE',None)
    slope=F(yb-ya,xb-xa)
    bias=ya-slope*xa
    residual=yc-(slope*xc+bias)
    return ('PAPER_MATCH' if abs(residual)<=limit else 'PAPER_MISMATCH',residual)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    a,b=('A',2,1),('B',8,5)
    fixed=(
        ((a,b,('C',5,3),1),('PAPER_MATCH',F(0))),
        ((a,b,('C',5,4),1),('PAPER_MATCH',F(1))),
        ((a,b,('C',5,5),1),('PAPER_MISMATCH',F(2))),
        ((a,b,('C',4,2),1),('PAPER_MATCH',F(-1,3))),
        ((a,b,('A',5,4),1),('NOT_HELD_OUT',None)),
        ((a,b,('C',2,1),1),('NOT_HELD_OUT',None)),
        ((a,b,('C',9,6),1),('OUTSIDE',None)),
        ((a,('B',2,5),('C',4,2),1),('INVALID',None)),
        ((b,a,('C',5,2),1),('PAPER_MATCH',F(-1))),
    )
    for args,want in fixed:
        check(review(*args),want)
    n=0
    for ya,yb,xc,yc,limit in product(range(3),range(3),range(3,8),range(6),range(3)):
        cross=6*yc-(8-xc)*ya-(xc-2)*yb
        expected=('PAPER_MATCH' if abs(cross)<=6*limit else 'PAPER_MISMATCH',F(cross,6))
        check(review(('A',2,ya),('B',8,yb),('C',xc,yc),limit),expected)
        n+=1
    print(f'PASS fixed={len(fixed)} independent={n} synthetic_only')
if __name__=='__main__':
    main()
