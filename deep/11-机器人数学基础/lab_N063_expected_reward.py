"""Offline finite probability and expectation, exact rational synthetic data."""
from fractions import Fraction as F

SAFE=[(2,35,F(1,2)),(4,40,F(1,2))]
FAST=[(6,25,F(19,20)),(-20,120,F(1,20))]

def E(rows,f):
    return sum(w*f(g,t) for g,t,w in rows)

def pmf(rows,f):
    p={}
    for g,t,w in rows:
        k=f(g,t)
        p[k]=p.get(k,F(0))+w
    assert sum(p.values())==1
    return p

def run():
    assert E(SAFE,lambda g,t:g)==3
    assert E(FAST,lambda g,t:g)==F(47,10)
    print("PASS distinct exact expected rewards")
    threshold=100
    risk=lambda rows:E(rows,lambda g,t:int(t>threshold))
    assert risk(SAFE)==0 and risk(FAST)==F(1,20)
    assert max(t for g,t,p in SAFE)<=threshold<max(t for g,t,p in FAST)
    assert E(FAST,lambda g,t:t)==F(119,4)<E(SAFE,lambda g,t:t)==F(75,2)
    print("PASS smaller mean latency and higher reward cannot certify hard bound")
    for p in [F(0),F(1,10),F(1,5),F(1,4),F(1)]:
        mixture=[(g,t,w*(1-p)) for g,t,w in SAFE]+[(g,t,w*p) for g,t,w in FAST]
        assert risk(mixture)==p/20
        assert E(mixture,lambda g,t:g)==3+F(17,10)*p
        assert (risk(mixture)<=F(1,100))==(p<=F(1,5))
    print("PASS exact mixture chance constraint, distinct from zero-risk support")
    rows=[(g,t,1) for g,t,n in [(2,35,10),(4,40,10),(6,25,19),(-20,120,1)]
          for _ in range(n)]
    actual=F(sum(g for g,t,w in rows),len(rows))
    assert actual==(E(SAFE,lambda g,t:g)+E(FAST,lambda g,t:g))/2
    assert pmf(FAST,lambda g,t: "tail" if t>100 else "nominal")=={"nominal":F(19,20),"tail":F(1,20)}
    print("PASS independent numbered-space enumeration and pushforward mass")
    a=[(3,0,F(1))]
    b=[(1,0,F(1,2)),(5,0,F(1,2))]
    assert E(a,lambda g,t:g)==E(b,lambda g,t:g)==3
    assert E(a,lambda g,t:(g-3)**2)==0 and E(b,lambda g,t:(g-3)**2)==4
    assert E(FAST,lambda g,t:max(t-100,0))==1
    assert max(E(FAST,lambda g,t:t)-100,0)==0
    print("PASS equal mean can hide spread and nonlinear penalty")
    a,b=lambda g,t:g,lambda g,t:-F(1,10)*t
    assert E(FAST,lambda g,t:a(g,t)+b(g,t))==E(FAST,a)+E(FAST,b)
    assert E(FAST,lambda g,t:g*t)!=E(FAST,a)*E(FAST,lambda g,t:t)
    print("PASS linearity needs no independence; product factorization does")
if __name__=="__main__":
    run()

