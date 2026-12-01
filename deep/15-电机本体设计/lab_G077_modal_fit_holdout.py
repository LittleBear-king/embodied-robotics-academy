"""Synthetic unit step with two known modes; no real data, settings or ratings."""
from math import exp,sqrt

TRAIN=(.25,.75,1.5,3.,6.)
HOLD=(.5,2.,4.5,8.,12.)

def unit_mode(t,tau):
    return 1-exp(-t/tau)

def true_y(t):
    return .35*unit_mode(t,1.)+.65*unit_mode(t,5.)

def rms_error(fn,times):
    return sqrt(sum((fn(t)-true_y(t))**2 for t in times)/len(times))

def fit1():
    taus=[j/20 for j in range(5,201)]
    return min(taus,key=lambda tau:rms_error(lambda t:unit_mode(t,tau),TRAIN))

def fit2():
    best=(float('inf'),None)
    for x in [j/4 for j in range(2,9)]:
        for y in [j/2 for j in range(6,15)]:
            basis=[unit_mode(t,x)-unit_mode(t,y) for t in TRAIN]
            target=[true_y(t)-unit_mode(t,y) for t in TRAIN]
            w=min(1,max(0,sum(a*b for a,b in zip(basis,target))/sum(a*a for a in basis)))
            e=rms_error(lambda t:w*unit_mode(t,x)+(1-w)*unit_mode(t,y),TRAIN)
            if e<best[0]:
                best=e,(x,y,w)
    return best[1]

def main():
    assert set(TRAIN).isdisjoint(HOLD)
    a=fit1(); x,y,w=fit2()
    assert (x,y)==(1.,5.) and abs(w-.35)<1e-12
    f=lambda t:w*unit_mode(t,x)+(1-w)*unit_mode(t,y)
    q=lambda t:unit_mode(t,a)
    assert rms_error(q,TRAIN)>.02 and rms_error(q,HOLD)>.02
    assert rms_error(f,HOLD)<1e-12 and f(0)==0 and abs(f(100)-1)<2e-9
    # Independent derivative at the origin for the manufactured two-mode curve.
    assert abs((f(1e-6)-f(0))/1e-6-(.35+.65/5))<3e-7
    print('PASS: fixed train vs unseen time holdout, two modes and independent derivative')
    print('one mode:',a,'holdout rms:',round(rms_error(q,HOLD),8))
    print('two modes:',x,y,w,'holdout rms:',round(rms_error(f,HOLD),12))
    print('No actual thermal measurement, experiment, parameters or approval.')

if __name__=='__main__':
    main()
