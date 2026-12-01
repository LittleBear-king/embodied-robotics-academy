"""Dimensionless two-node manufactured thermal network, not hardware."""
from math import sqrt,exp

PW,PC=1.0,.5
RW,RA=2.0,3.0
CW,CC=2.0,4.0
SS=(6.5,4.5)
LAM1=(-11+sqrt(73))/48
LAM2=(-11-sqrt(73))/48

def near(a,b,err=1e-11):
    assert abs(a-b)<err,(a,b)

def exact(t):
    out=[]
    for steady,q,c in zip(SS,(PW,PC),(CW,CC)):
        first=(q/c+LAM2*steady)/(LAM1-LAM2)
        second=-steady-first
        out.append(steady+first*exp(t*LAM1)+second*exp(t*LAM2))
    return tuple(out)

def step_run(h,n):
    w=c=0.0
    for _ in range(n):
        flow=(w-c)/RW
        removed=c/RA
        nw=w+h*(PW-flow)/CW
        nc=c+h*(PC+flow-removed)/CC
        near(CW*(nw-w)+CC*(nc-c),h*(PW+PC-removed))
        w,c=nw,nc
    return w,c

def error(got,want):
    return max(abs(a-b) for a,b in zip(got,want))

def main():
    near((SS[0]-SS[1])/RW,PW)
    near(SS[1]/RA,PW+PC)
    assert error(exact(0),(0,0))<1e-11
    assert error(exact(500),SS)<1e-9
    errors=[error(step_run(h,round(8/h)),exact(8)) for h in (.2,.1,.05)]
    assert 1.9<errors[0]/errors[1]<2.1 and 1.9<errors[1]/errors[2]<2.1
    # Multiple fictitious winding nodes simultaneously heat the same case.
    p=(1.,.5)
    wall=RA*sum(p)
    peaks=[wall+RW*q for q in p]
    wrong=[(RA+RW)*q for q in p]
    assert peaks==[6.5,5.5] and wrong==[5.,2.5]
    print('PASS: independent modal transient vs conservative stepping, steady and shared case')
    print('synthetic error at 8:',*(round(e,7) for e in errors))
    print('shared case fictitious peaks',peaks,'wrong independent-case result',wrong)
    print('Synthetic mathematical network; no actual temperatures or product approval.')

if __name__=='__main__':
    main()
