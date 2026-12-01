"""Manufactured load/no-load torque, matched mechanical angle only."""
from math import cos, sin, pi, sqrt, isclose
from cmath import exp

N=512
TH=[2*pi*k/N for k in range(N)]
# Re(C exp(i m theta)); imaginary part is NEGATIVE sine coefficient.
BASE={24:1.2-0.5j,48:0.3+0.2j}
DELTA={6:0.44j,24:-0.95+0.4j,48:0.1-0.07j}
MEAN=2.75
ORDERS=tuple(sorted(BASE.keys() | DELTA.keys()))

def waves(coeff, phase=0):
    return [sum(c.real*cos(m*(t+phase))-c.imag*sin(m*(t+phase))
                for m,c in coeff.items()) for t in TH]

def project(trace,m):
    assert 0<m<N//2
    return 2/N*sum(y*exp(-1j*m*t) for t,y in zip(TH,trace))

def eq(a,b,atol=2e-12):
    assert abs(a-b)<atol,(a,b)

def stats(x):
    mu=sum(x)/len(x)
    return mu,sqrt(sum((a-mu)**2 for a in x)/len(x)),min(x),max(x)

def main():
    b=waves(BASE)
    d=waves(DELTA)
    loaded=[MEAN+x+y for x,y in zip(b,d)]
    inc=[x-y for x,y in zip(loaded,b)]
    mu,rms,lo,hi=stats(loaded)
    eq(mu,MEAN)
    eq(sum(inc)/N,MEAN)
    coeff={m:project(loaded,m) for m in ORDERS}
    for m,c in coeff.items():
        eq(c,BASE.get(m,0)+DELTA.get(m,0))
        eq(project(inc,m),DELTA[m])
    eq(rms,sqrt(sum(abs(c)**2 for c in coeff.values())/2))
    reconstructed=waves(coeff)
    assert max(abs(x-MEAN-y) for x,y in zip(loaded,reconstructed))<2e-12
    # Magnitude-only subtraction loses vector direction.
    wrong=abs(coeff[24])-abs(BASE[24])
    assert wrong<0<abs(DELTA[24])
    # One-sample coordinate mismatch preserves RMS but poisons the subtraction.
    angle=2*pi/N
    rotated=waves(BASE,angle)
    bad=[x-y for x,y in zip(loaded,rotated)]
    for m in BASE:
        eq(project(rotated,m),BASE[m]*exp(1j*m*angle))
    eq(stats(b)[1],stats(rotated)[1])
    assert abs(project(bad,24)-DELTA[24])>0.3
    # Zero-mean round trip / independent pointwise check at the real angular zero.
    eq(loaded[0],sum(c.real for c in coeff.values())+MEAN)
    eq(lo,min(loaded))
    eq(hi,max(loaded))
    print('PASS: matched subtraction, vector cancellation, Parseval, angle-reference failure')
    print(f'loaded synthetic mean={mu:.6f} ac-rms={rms:.6f} sampled min={lo:.6f} max={hi:.6f}')
    print(f'm24 no-load={BASE[24]} load={coeff[24]} inferred delta={project(inc,24)}')
    print(f'one-index mismatch delta24 error={abs(project(bad,24)-DELTA[24]):.6f}')
    print('synthetic learning evidence only; no machine or approval')

if __name__=='__main__':
    main()
