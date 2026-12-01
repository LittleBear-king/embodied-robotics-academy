"""Manufactured periodic no-load angle sequence; no hardware or actual motor."""
from math import cos,sin,tau,gcd,lcm,isclose
from functools import reduce
import cmath

Z,P=8,6
TERMS=((24,.006,.3),(48,.002,-.7),(72,.001,.4))


def energy(theta,terms=TERMS):
    return sum(a*cos(h*theta+ph) for h,a,ph in terms)


def slope_torque(theta,terms=TERMS):
    return sum(h*a*sin(h*theta+ph) for h,a,ph in terms)


def fd(theta,dt=1e-6):
    return -(energy(theta+dt)-energy(theta-dt))/(2*dt)


def axis(n,start=0.):
    return [start+tau*i/n for i in range(n)]


def coefficient(y,k):
    n=len(y)
    return 2*sum(v*cmath.exp(-1j*tau*j*k/n) for j,v in enumerate(y))/n


def confirmed_order(terms):
    active=[h for h,a,ph in terms if a!=0]
    return reduce(gcd,active) if active else None   # constant has no discrete smallest period


def max_delta(y,y2):
    return max(abs(a-b) for a,b in zip(y,y2))


def verify():
    n=360
    x=axis(n)
    cand=lcm(Z,P)
    assert cand==24 and confirmed_order(TERMS)==24
    assert confirmed_order(((48,.1,0.),(96,.05,.5)))==48
    assert confirmed_order(((24,0.,0.),)) is None
    for k in (Z,P,cand):
        assert max_delta([slope_torque(t) for t in x],
                         [slope_torque(t+tau/k) for t in x])<1e-12
    assert max_delta([slope_torque(t) for t in x],
                     [slope_torque(t+tau/(2*cand)) for t in x])>.1
    y=list(map(slope_torque,x))
    assert max_delta(y,list(map(fd,x)))<1e-8
    assert abs(sum(y)/n)<1e-14
    for h,a,ph in TERMS:
        assert abs(coefficient(y,h)+1j*h*a*cmath.exp(1j*ph))<1e-13
    alias=[sin(24*t+.3) for t in axis(40)]
    predicted=[-sin(16*t-.3) for t in axis(40)]
    assert max_delta(alias,predicted)<1e-12
    c=coefficient(alias,16)
    assert abs(c-1j*cmath.exp(-.3j))<1e-13
    assert not isclose(fd(.07),-slope_torque(.07),abs_tol=1e-3)
    return cand,c


if __name__=="__main__":
    order,c=verify()
    print("PASS: symmetry candidate, active minimum period, negative derivative and signed alias")
    print("synthetic order",order,"degrees",360/order,"negative derivative at 0.07:",round(fd(.07),8))
    print("40 samples: true +24 folds as -16, positive-bin coefficient:",c)
    print("synthetic coefficients",[(h,round(abs(coefficient(list(map(slope_torque,axis(360))),h)),6))
                                   for h,_,_ in TERMS])
    print("TEACHING ONLY: no actual cogging, speed, machine or approval.")
