"""Exact sampling distributions and scene-clustering counterexamples, offline."""
from itertools import product
from fractions import Fraction as F

def weighted_choices(n):
    return product((-1,1),repeat=n)

def variance_iid(n,k=1):
    es=[]
    for signs in weighted_choices(n):
        expanded=[s for s in signs for _ in range(k)]
        es.append(F(sum(expanded),len(expanded)))
    assert sum(es)==0
    return sum(x*x for x in es)/len(es)

def markov_variance(n,rho):
    probs=[]
    ms=F(0)
    for signs in weighted_choices(n):
        weight=F(1,2)
        for a,b in zip(signs,signs[1:]):
            weight*=(1+rho*a*b)/2
        probs.append(weight)
        ms+=weight*F(sum(signs)**2,n*n)
    assert sum(probs)==1
    return ms

def run():
    assert variance_iid(4,4)==F(1,4)
    assert variance_iid(16)==F(1,16)
    print("PASS same sixteen frames, different effective information")
    for n in [2,4,8]:
        assert variance_iid(n,1)==variance_iid(n,8)==F(1,n)
    assert variance_iid(1,64)==1
    print("PASS duplicating within one scene cannot force a law of large numbers")
    n=6
    rho=F(1,2)
    theoretical=(n+2*sum((n-k)*rho**k for k in range(1,n)))/n**2
    assert theoretical==F(25,64)==markov_variance(n,rho)
    assert theoretical>F(1,n)==markov_variance(n,F(0))
    assert markov_variance(n,F(1))==1
    print("PASS finite-lag covariance sum agrees with exact Markov enumeration")
    sizes=(1,3)
    values=(0,1)
    assert F(sum(values),len(values))==F(1,2)
    assert F(sum(n*v for n,v in zip(sizes,values,strict=True)),sum(sizes))==F(3,4)
    unequal=[F(a,4)+F(3*b,4) for a,b in weighted_choices(2)]
    assert sum(v*v for v in unequal)/4==F(5,8)>variance_iid(2)
    print("PASS unequal scene sizes change the estimand under frame weighting")
    n=8
    delta=F(1,2)
    seq=[F(sum(st),n) for st in weighted_choices(n)]
    fail=F(sum(abs(x)>=delta for x in seq),len(seq))
    assert fail==F(37,128)<=F(1,n)/delta**2
    print("PASS exact sampling tail and Chebyshev bound")
    n=4
    k=4
    true=variance_iid(n,k)
    naive=F(1,n*k)
    assert true/naive==k and true-naive==F(3,16)
    assert variance_iid(n*2,k)==true/2
    print("PASS adding independent scenes reduces variance, copies merely inflate n")
if __name__=="__main__":
    run()

