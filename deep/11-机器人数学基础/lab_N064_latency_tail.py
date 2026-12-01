"""Exact continuous-density integration and quantiles for a synthetic delay."""
from fractions import Fraction as F

SAFE=[(30,50,F(1))]
FAST=[(15,35,F(19,20)),(100,160,F(1,20))]

def probability(pieces,lo,hi):
    return sum(w*max(0,min(hi,b)-max(lo,a))/F(b-a)
               for a,b,w in pieces)
def cdf(pieces,t):
    return probability(pieces,min(a for a,b,w in pieces),t)
def mean(pieces):
    return sum(w*F(a+b,2) for a,b,w in pieces)
def quantile(pieces,p):
    if not 0<p<=1:raise ValueError("this demo supports 0 < p <= 1")
    total=F(0)
    for a,b,w in pieces:
        if p<=total+w:
            return a+(p-total)*(b-a)/w
        total+=w
    raise ValueError("weights do not total one")

def run():
    for dist in [SAFE,FAST]:
        assert probability(dist,0,200)==1
        assert probability(dist,100,100)==0
        assert cdf(dist,0)==0 and cdf(dist,200)==1
    assert mean(SAFE)==40 and mean(FAST)==F(121,4)
    print("PASS normalized density and the faster mean")
    assert probability(SAFE,110,200)==0
    assert probability(FAST,110,200)==F(1,24)==1-cdf(FAST,110)
    assert probability(FAST,100,110)==F(1,120)
    print("PASS exact tail mass by interval area and CDF complement")
    assert quantile(FAST,F(19,20))==35 and cdf(FAST,50)==F(19,20)
    assert quantile(FAST,F(99,100))==148
    assert quantile(SAFE,F(99,100))==F(249,5)
    assert cdf(FAST,148)==F(99,100)
    print("PASS leftmost percentile across a flat CDF and the heavier tail")
    sec=[(F(a,1000),F(b,1000),w) for a,b,w in FAST]
    assert mean(sec)*1000==mean(FAST)
    assert probability(sec,F(110,1000),F(200,1000))==F(1,24)
    assert quantile(sec,F(99,100))*1000==148
    print("PASS unit change preserves probability, not numerical density")
    observed_mass=cdf(FAST,110)
    first_moment=F(19,20)*25+F(1,1200)*F(110**2-100**2,2)
    assert observed_mass==F(23,24)
    assert first_moment/observed_mass==F(591,23)<mean(FAST)
    assert probability(FAST,110,200)*(135-110)==F(25,24)
    print("PASS censoring lowers the observed conditional mean, excess stays positive")
    # Numeric-looking density height must be multiplied by an interval width.
    assert F(1,1200)!=probability(FAST,110,160)
    assert cdf(FAST,99)==cdf(FAST,100)==F(19,20)
    assert quantile(FAST,1)==160
    assert cdf(SAFE,49)==cdf(FAST,49)==F(19,20)
    assert cdf(SAFE,40)<cdf(FAST,40) and cdf(SAFE,110)>cdf(FAST,110)
    print("PASS density height, flat CDF and support endpoint are distinct")
if __name__=="__main__":
    run()

