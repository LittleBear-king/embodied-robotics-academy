"""Rational fixed-point worksheets only. No target build or device data."""
from fractions import Fraction as F
from itertools import product
import sys

MIN,MAX=-32768,32767


def choose(frac):
    scale=1<<frac
    return MIN<=-8*scale and 8*scale<=MAX and F(1,2*scale)<=F(1,4096)


def quant(x,frac):
    y=x*(1<<frac)
    q,r=divmod(y.numerator,y.denominator)
    twice=2*r
    if twice>y.denominator or (twice==y.denominator and q%2):
        q+=1
    return q if MIN<=q<=MAX else None


def oracle(x,frac):
    out=round(x*(1<<frac))
    return out if MIN<=out<=MAX else None


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    fixed=(
        (F(-8),11,-16384),(F(8),11,16384),
        (F(-8),12,-32768),(F(8),12,None),
        (F(-3,4096),11,-2),(F(-1,4096),11,0),
        (F(1,4096),11,0),(F(3,4096),11,2),
        (F(32767,2048),11,32767),(F(-16),11,-32768),
    )
    for x,f,w in fixed:
        check(quant(x,f),w)
        check(oracle(x,f),w)
    check([f for f in range(10,14) if choose(f)],[11])
    n=0
    for i,f in product(range(-65538,65539),range(10,14)):
        x=F(i,4096)
        q=quant(x,f)
        check(q,oracle(x,f))
        if q is not None:
            check(abs(x-F(q,1<<f))<=F(1,2*(1<<f)),True)
        n+=1
    print(f"{len(fixed)} anchors; {n} rational grid comparisons; unique F=11")
    if "report" in sys.argv:
        for x,f,w in fixed:
            print(x,f,w)


if __name__=="__main__":
    main()
