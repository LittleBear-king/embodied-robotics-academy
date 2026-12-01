"""Offline synthetic geometry only, standard library."""
from math import hypot, isclose
from fractions import Fraction as F

P = (3.0, 4.0)
B = (0.0, 0.0)
MEAS = 4.0

def residual(p, b=B, measurement=MEAS):
    return hypot(p[0]-b[0], p[1]-b[1])-measurement

def grad(p, b=B):
    dx,dy = p[0]-b[0],p[1]-b[1]
    distance = hypot(dx,dy)
    if distance == 0:
        raise ValueError("distance has no gradient at the beacon")
    return dx/distance,dy/distance

def central(fn,p,i,h):
    plus,minus=list(p),list(p)
    plus[i]+=h
    minus[i]-=h
    return (fn(plus)-fn(minus))/(2*h)

def check_pair(actual,expected,tol=1e-10):
    assert all(isclose(a,b,abs_tol=tol,rel_tol=0)
               for a,b in zip(actual,expected,strict=True))

def run():
    assert residual(P)==1
    check_pair(grad(P),(float(F(3,5)),float(F(4,5))))
    hx,hy=0.1,0.2
    observed=residual((P[0]+hx,P[1]+hy))-residual(P)
    prediction=.6*hx+.8*hy
    assert abs(observed-prediction)<0.001
    print("PASS hand triangle, residual and two-axis prediction")
    for i,target in enumerate(grad(P)):
        errors=[abs(central(residual,P,i,h)-target) for h in [.1,.05,.025,.0125]]
        assert all(a>b>0 for a,b in zip(errors,errors[1:]))
        assert 3.99<errors[-2]/errors[-1]<4.01
    print("PASS independent coordinate central differences")
    weight=4.0
    second=(3.0,0.0)
    objective=lambda p:(residual(p)**2+weight*residual(p,second,5.0)**2)/2
    assert objective(P)==2.5
    check_pair([central(objective,P,i,1e-4) for i in range(2)],(.6,-3.2),1e-8)
    wrong=lambda p: residual(p)**2+weight*residual(p,second,5.0)**2
    check_pair([central(wrong,P,i,1e-4) for i in range(2)],(1.2,-6.4),2e-8)
    print("PASS weighted squared residual sign and factor-of-two control")
    pcm=tuple(x*100 for x in P)
    cm_input=lambda p:residual((p[0]/100,p[1]/100))
    cm_both=lambda p:100*cm_input(p)
    check_pair([central(cm_input,pcm,i,.01) for i in range(2)],(.006,.008),1e-10)
    check_pair([central(cm_both,pcm,i,.01) for i in range(2)],(.6,.8),1e-8)
    print("PASS metre/centimetre interface conversion")
    for i in range(2):
        assert central(residual,B,i,.01)==0
        shift=[0.0,0.0]; shift[i]=.01
        assert isclose((residual(shift)-residual(B))/.01,1.0)
    try:
        grad(B)
    except ValueError:
        print("PASS beacon singularity despite zero central differences")
    else:
        raise AssertionError("beacon derivative incorrectly returned")
    mixed=lambda p:p[0]*p[1]/hypot(*p) if p[0] or p[1] else 0
    assert all(central(mixed,B,i,.01)==0 for i in range(2))
    assert isclose(mixed((.01,.01))/.01,1/2**.5)
    print("PASS existing partials do not imply a linear total derivative")
if __name__=="__main__":
    run()

