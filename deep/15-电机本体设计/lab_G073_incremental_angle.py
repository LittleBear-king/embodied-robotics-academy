"""Synthetic incremental-vs-secant and frequency/angle consistency only."""
from fractions import Fraction as F

ANGLE={'0':F(1),'45':F(0),'90':F(-1),'180':F(1)}
IB=F(1)
BETA=F(1,20)

def lbase(angle):
    return F(2)+F(1,2)*ANGLE[angle]

def linked(i,angle):
    return lbase(angle)*i+BETA*i**3

def nominal(angle):
    return lbase(angle)+3*BETA*IB**2

def imag_response(omega,angle,noise):
    assert omega>0
    artifact=F(0) if omega<=3 else F(1,5)
    return omega*(nominal(angle)+artifact)+noise

def bound(z,omega,unc):
    return ((z-unc)/omega,(z+unc)/omega)

def main():
    for a in ANGLE:
        n=nominal(a)
        for h in (F(1,4),F(1,8),F(1,16)):
            fd=(linked(IB+h,a)-linked(IB-h,a))/(2*h)
            assert fd-n==BETA*h*h
        assert linked(IB,a)/IB!=n
        ends=[bound(imag_response(w,a,e),w,F(1,50))
              for w,e in [(F(1),F(1,100)),(F(2),F(-1,100)),(F(3),F(1,100))]]
        lo,hi=max(t[0] for t in ends),min(t[1] for t in ends)
        assert lo<=n<=hi
        out=bound(imag_response(F(4),a,F(0)),F(4),F(1,50))
        assert out[0]>hi   # known mismatch, not pooled into a mean.
        print(a,'synthetic local differential',n,'overlap',lo,hi)
    assert nominal('0')==nominal('180')>nominal('45')>nominal('90')
    print('PASS: analytic incremental vs finite difference, bounds and non-poolable band')
    print('No actual measurement, frequency, current, winding or approval.')

if __name__=='__main__':
    main()
