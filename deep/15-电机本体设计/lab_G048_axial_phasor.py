"""Synthetic centered linear axial shift: no physical geometry or rating."""
from cmath import exp
from math import pi, sin, cos

def sinc(x):
    return sin(x)/x if x else 1.

def slices(m,beta,n,center=0.):
    return sum(exp(1j*m*(center+beta*((j+.5)/n-.5))) for j in range(n))/n

def weighted(offsets,weights,m):
    assert len(offsets)==len(weights) and len(weights)>0
    assert min(weights)>=0 and sum(weights)>0
    return sum(w*exp(1j*m*x) for x,w in zip(offsets,weights))/sum(weights)

def main():
    b=2*pi/24
    for m in (0,4,12,24,30):
        a=m*b/2
        q=100000
        # Independent real-space Simpson integration, using centered cosine.
        s=(2*cos(a)+sum((4 if j%2 else 2)*cos(m*b*(j/q-.5)) for j in range(1,q)))/(3*q)
        assert abs(s-sinc(a))<2e-12
        for n in (4,8,16,64):
            z=slices(m,b,n)
            assert abs(z.imag)<1e-12
            # Composite-midpoint second derivative bound; mean integral on unit interval.
            assert abs(z-sinc(a)) <= (m*b)**2/(24*n*n)+1e-12
    # Aliasing/resonance of four axial stations for four full harmonic turns.
    assert abs(slices(96,b,4)+1)<1e-12 and abs(sinc(96*b/2))<1e-12
    # Unequal axial weights destroy mirror cancellation of imaginary contribution.
    zw=weighted((-b/4,b/4),(3,1),24)
    assert abs(zw+0.5j)<1e-12
    assert abs(slices(4,b,64,0.14)-slices(4,b,64)*exp(0.56j))<2e-12
    assert sinc(30*b/2)<0
    print('PASS: continuous sinc vs Simpson, midpoint error bound, axial alias, weight asymmetry')
    print('synthetic fundamental attenuation:',sinc(4*b/2),'candidate null:',sinc(24*b/2))
    print('four stations at order 96:',slices(96,b,4),'weighted order 24:',zw)
    print('no fabrication, no actual motor or performance approval')

if __name__=='__main__':
    main()
