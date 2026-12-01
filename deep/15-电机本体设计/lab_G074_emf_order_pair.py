"""Synthetic magnetic-linkage derivative and phase/line spectra, no real test."""
from math import sin,cos,pi,sqrt,gcd
from cmath import exp
from functools import reduce

P=5
W=1.2
N=1024
TERMS={1:(.4,.3),3:(.06,-.17),5:(.02,.11)}
TH=[2*pi*j/N for j in range(N)]

def linking(t,phase):
    return sum(a*cos(n*(P*t+phase)+phi) for n,(a,phi) in TERMS.items())

def emf(t,phase):
    return sum(a*n*P*W*sin(n*(P*t+phase)+phi) for n,(a,phi) in TERMS.items())

def project(y,k):
    return 2/N*sum(x*exp(-1j*k*t) for x,t in zip(y,TH))

def rms(y):
    return sqrt(sum(x*x for x in y)/N)

def main():
    shift=-2*pi/3
    va=[emf(t,0) for t in TH]
    vb=[emf(t,shift) for t in TH]
    line=[a-b for a,b in zip(va,vb)]
    pc={n:project(va,P*n) for n in TERMS}
    lc={n:project(line,P*n) for n in TERMS}
    for n in TERMS:
        assert abs(lc[n]-pc[n]*(1-exp(1j*n*shift)))<2e-12
    assert abs(lc[3])<2e-12 and abs(pc[3])>.1
    assert abs(abs(lc[1])/abs(pc[1])-sqrt(3))<2e-12
    assert abs(rms(va)-sqrt(sum(abs(c)**2 for c in pc.values())/2))<2e-12
    assert abs(rms(line)/rms(va)-sqrt(3))>.01
    limits={k for k in range(1,40) if abs(project(va,k))>1e-10}
    assert limits=={5,15,25} and reduce(gcd,limits)==P
    h=1e-6
    assert max(abs(-W*(linking(t+h,0)-linking(t-h,0))/(2*h)-emf(t,0)) for t in TH)<2e-8
    print('PASS: analytic vs sampled linkage derivative, mechanical order, phase/line and triplen')
    print('synthetic + mechanical orders:',sorted(limits),'phase vs line total rms:',rms(va),rms(line))
    print('No actual rotation, wiring, open-circuit procedure, speed or qualification.')

if __name__=='__main__':
    main()
