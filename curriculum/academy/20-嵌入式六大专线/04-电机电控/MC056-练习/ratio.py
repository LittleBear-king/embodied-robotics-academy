from fractions import Fraction as F
from itertools import product
from math import lcm


def validate(r,sign):
    if not isinstance(r,F) or r <= 0 or sign not in (-1,1):
        raise ValueError('invalid rational coordinate contract')


def fixed(x,r,sign=1,offset=0):
    validate(r,sign)
    return sign*F(x)/r+offset


def phases(phase,r,sign=1,offset=0):
    validate(r,sign)
    if not 0<=phase<1:
        raise ValueError('phase outside one turn')
    return sorted({fixed(phase+k,r,sign,offset)%1
                   for k in range(r.numerator)})


def envelope(xlo,xhi,rlo,rhi,sign=1,blo=0,bhi=0):
    validate(rlo,sign)
    validate(rhi,sign)
    if xlo>xhi or rlo>rhi or blo>bhi:
        raise ValueError('inverted interval')
    vals=[fixed(x,r,sign,b)
          for x,r,b in product((xlo,xhi),(rlo,rhi),(blo,bhi))]
    return min(vals),max(vals)


def check(actual,expected):
    if actual!=expected:
        raise AssertionError((actual,expected))


if __name__=='__main__':
    r=F(5,2)
    check(fixed(3,r,-1,F(1,10)),F(-11,10))
    check(fixed(F(1,8),r),F(1,20))
    check(phases(F(1,4),r),[F(j,10) for j in (1,3,5,7,9)])
    check(envelope(F(7,8),F(9,8),F(2),F(3)),(F(7,24),F(9,16)))
    check(envelope(-1,2,F(2),F(3),-1),(-1,F(1,2)))
    check(envelope(-1,-1,r,r,1,F(-1,10),F(1,10)),(F(-1,2),F(-3,10)))
    for args in ((F(1),F(0),1),(F(1),F(2),0),(F(1),F(-2),1)):
        try:
            fixed(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid mapping accepted')
    n=0
    for p,q,w,s,off in product(range(1,9),range(1,9),range(8),
                               (-1,1),(F(0),F(1,5))):
        r=F(p,q)
        z=F(w,8)
        # Independent integer grid: represent all phase numerators in
        # common denominator and sweep two unreduced periods.
        den=lcm(8*p,off.denominator)
        start=s*w*q*(den//(8*p))+int(off*den)
        step=s*8*q*(den//(8*p))
        expected=sorted(F((start+k*step)%den,den) for k in range(p*2))
        check(phases(z,r,s,off),sorted(set(expected)))
        n+=1
    m=0
    for lo,span,p,q,s,b in product(range(-4,5),range(5),range(1,5),
                                   range(4),(-1,1),(-1,0,1)):
        xl,xh=F(lo,2),F(lo+span,2)
        rl,rh=F(p,2),F(p+q,2)
        corners=[x*g for x in (xl,xh) for g in (F(1)/rh,F(1)/rl)]
        left,right=min(corners),max(corners)
        if s<0:
            left,right=-right,-left
        check(envelope(xl,xh,rl,rh,s,b-1,b+1),(left+b-1,right+b+1))
        m+=1
    print('fixed 5/2 branches=1/10,3/10,5/10,7/10,9/10; input error=1/8 -> output=1/20')
    print('independent integer orbit comparisons:',n)
    print('independent reciprocal-interval comparisons:',m)
