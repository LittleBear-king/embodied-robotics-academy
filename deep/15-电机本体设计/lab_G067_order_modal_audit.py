"""Paper synthetic order channels and scalar modal transfer, not diagnosis."""
from math import sin,cos,pi,hypot
from cmath import exp

N=256
T=[2*pi*j/N for j in range(N)]
OMEGAS=(1.,1.5,2.)
W0=6.
ZETA=.08

def gain(w):
    return 1/hypot(1-(w/W0)**2,2*ZETA*w/W0)

def project(seq,n):
    return (2/N)*sum(y*exp(-1j*n*t) for y,t in zip(seq,T))

def synth(w):
    coeffs={1:.2*w*w*gain(w)*exp(.3j),4:.45*gain(4*w)*exp(-.2j)}
    return [sum(c.real*cos(n*t)-c.imag*sin(n*t) for n,c in coeffs.items())
            for t in T], coeffs

def main():
    amps=[]
    for w in OMEGAS:
        y,c=synth(w)
        for n in range(1,9):
            assert abs(project(y,n)-c.get(n,0))<2e-12
        amps.append(abs(c[4]))
        print('synthetic speed',w,'orders -> frequencies:',w,4*w,'m4 amplitude',round(abs(c[4]),6))
    assert amps[1]>max(amps[0],amps[2])
    # One condition offers exactly coincident predicted +4 and a fixed-frequency line.
    assert W0/OMEGAS[1]==4 and W0/OMEGAS[0]!=4 and W0/OMEGAS[2]!=4
    # At the middle condition, distinct same-order source allocations are indistinguishable.
    y,c=synth(OMEGAS[1])
    fixed=.3j
    transfer=c[4]-fixed
    alt=[(c[1]*exp(1j*t)+(fixed+transfer)*exp(4j*t)).real for t in T]
    assert max(abs(a-b) for a,b in zip(y,alt))<2e-12
    print('PASS: direct-vs-order coefficients, synthetic modal boost and coincidence ambiguity')
    print('No real speed, measurement, fault diagnosis, balancing action or approval.')

if __name__=='__main__':
    main()
