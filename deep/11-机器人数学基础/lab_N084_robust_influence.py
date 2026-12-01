from fractions import Fraction as Q
from math import isclose
from statistics import median


DATA = (-1,0,0,1,20)
TRUTH = 0


def psi(r,d=1):
    return max(-d,min(d,r))


def huber(r,d=1):
    return r*r/2 if abs(r)<=d else d*(abs(r)-d/2)


def weight(r,d=1):
    return 1 if abs(r)<=d else d/abs(r)


def score(theta, data=DATA,d=1):
    return sum(psi(theta-z,d) for z in data)


def main():
    ls=Q(sum(DATA),len(DATA))
    assert ls==4 and median(DATA)==0
    theta=Q(1,3)
    assert [theta-x for x in DATA]==[Q(4,3),Q(1,3),Q(1,3),Q(-2,3),Q(-59,3)]
    assert [weight(theta-x) for x in DATA]==[Q(3,4),1,1,1,Q(3,59)]
    assert score(theta)==0
    assert sum(weight(theta-z)*z for z in DATA)/sum(weight(theta-z) for z in DATA)==theta
    print("PASS exact Huber score and weights distinguish mean, robust, and median")
    for q in (Q(-2),Q(-1),Q(0),theta,Q(1,2),Q(1),Q(5)):
        assert score(q)* (q-theta)>=0
        assert sum(huber(q-x,Q(1)) for x in DATA)>=sum(huber(theta-x,Q(1)) for x in DATA)
    current=float(ls)
    for _ in range(80):
        weights=[weight(current-z) for z in DATA]
        current=sum(w*z for w,z in zip(weights,DATA))/sum(weights)
    assert isclose(current,float(theta),abs_tol=1e-9)
    print("PASS independent piecewise convex root and IRLS fixed point")
    assert score(theta,(-1,0,0,1,2000))==0
    assert Q(sum((-1,0,0,1,2000)),5)==400
    assert psi(-1000)==-1 and psi(1000)==1
    print("PASS response-outlier influence bounded with fixed location design")
    c=1000
    assert score(c*theta,tuple(c*z for z in DATA),c)==0
    assert score(c*theta,tuple(c*z for z in DATA),1)!=0
    print("PASS residual-unit invariance requires scaling threshold")
    t=Q(20003,10003)
    r=(t-1,100*t-200)
    assert all(abs(v)<=1 for v in r)
    assert 3*psi(r[0])+100*psi(r[1])==0 and abs(t-1)>Q(99,100)
    print("PASS high-leverage mismatch can evade bounded residual weights")
    coherent=(0,0,5,5,5)
    assert score(Q(13,3),coherent)==0
    assert median(coherent)==5 and abs(Q(13,3)-TRUTH)>4
    print("PASS majority coherent wrong associations defeat residual-only robustness")


if __name__=="__main__":
    main()

