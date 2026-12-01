"""Exact paired scene bootstrap and repeat-sampling coverage, offline."""
from fractions import Fraction as F
from itertools import product
from math import comb

A=(2,4,6,8)
B=(3,4,9,8)
D=tuple(b-a for a,b in zip(A,B,strict=True))

def mean(data):
    return F(sum(data),len(data))
def var(data):
    m=mean(data)
    return sum((v-m)**2 for v in data)/len(data)
def resampled_means(data):
    n=len(data)
    return [mean([data[i] for i in ix]) for ix in product(range(n),repeat=n)]
def left_q(values,p):
    ix=(len(values)*p.numerator+p.denominator-1)//p.denominator-1
    return sorted(values)[ix]

def run():
    n=len(D)
    assert D==(1,0,3,0) and mean(D)==1
    assert mean(B)-mean(A)==mean(D)
    paired=resampled_means(D)
    assert len(paired)==256 and mean(paired)==1 and var(paired)==F(3,8)
    print("PASS exact paired scene estimate and bootstrap variance")
    lower,upper=left_q(paired,F(1,40)),left_q(paired,F(39,40))
    assert (lower,upper)==(F(0),F(9,4))
    assert paired.count(F(0))==16
    assert sum(x>upper for x in paired)==5
    assert sum(x<upper for x in paired)==243
    masses={0:F(1)}
    for _ in D:
        new={}
        for s,p in masses.items():
            for d in D:
                new[s+d]=new.get(s+d,F(0))+p/4
        masses=new
    assert all(F(paired.count(F(s,4)),256)==p for s,p in masses.items())
    print("PASS reproducible empirical percentile endpoints with ties")
    unpaired=[y-x for x in resampled_means(A) for y in resampled_means(B)]
    assert mean(unpaired)==1 and var(unpaired)==F(23,8)
    cov=sum((a-mean(A))*(b-mean(B)) for a,b in zip(A,B,strict=True))/n
    assert cov==5 and var(D)==var(A)+var(B)-2*cov
    print("PASS destroying the pair structure changes uncertainty, not point estimate")
    frames=tuple(d for d in D for _ in [0,1])
    assert mean(frames)==mean(D)
    assert var(frames)/len(frames)==F(3,16)
    print("PASS treating deliberate duplicates as independent narrows interval inputs")
    theta=10
    # Coverage of a known interval construction is judged across datasets.
    for m in [2,3,4,6]:
        samples=[tuple(theta+s for s in signs) for signs in product([-1,1],repeat=m)]
        cover=F(sum(min(x)<=theta<=max(x) for x in samples),len(samples))
        assert cover==1-F(2,2**m)
    assert 1-F(2,2**4)==F(7,8)
    print("PASS repeat-sampling coverage differs from an interval's nominal label")
    assert var(paired)==var(D)/n
    a,b=left_q(D,F(1,40)),left_q(D,F(39,40))
    assert (a,b)==(0,3) and (a,b)!=(lower,upper)
    assert sum(comb(4,k) for k in range(5))==16
    print("PASS spread of raw effects is not uncertainty of the mean")
if __name__=="__main__":
    run()

