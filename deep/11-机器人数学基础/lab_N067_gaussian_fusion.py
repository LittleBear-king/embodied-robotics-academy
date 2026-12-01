"""Exact joint/conditional Gaussian fixture; offline standard-library arithmetic."""
from fractions import Fraction as F

def solve2(m,y):
    (a,b),(c,d)=m
    det=a*d-b*c
    if det==0:raise ValueError("singular 2x2 block")
    return (d*y[0]-b*y[1])/det,(-c*y[0]+a*y[1])/det

def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))

R=((F(1),F(1,2)),(F(1,2),F(1)))
V=((F(5),F(9,2)),(F(9,2),F(5)))
C=(F(4),F(4))
z=(F(1),F(2))

def run():
    assert tuple(tuple(x+4 for x in row) for row in R)==V
    assert V[0][0]*V[1][1]-V[0][1]**2==F(19,4)
    print("PASS joint and marginal covariance assembled independently")
    k=solve2(V,C)
    mean=dot(k,z)
    variance=4-dot(k,C)
    assert k==(F(8,19),F(8,19))
    assert (mean,variance)==(F(24,19),F(12,19))
    assert variance<F(4,5)<4
    print("PASS Schur conditional mean and variance")
    s=solve2(R,(F(1),F(1)))
    info=F(1,4)+sum(s)
    eta=dot(z,s)
    assert info==F(19,12) and eta==2
    assert (eta/info,1/info)==(mean,variance)
    print("PASS independent precision accumulation and scalar quadratic completion")
    p1=F(1,4)+1
    u1=F(1)
    z2=z[1]-z[0]/2
    gain=F(1,2)
    residual_noise=F(3,4)
    assert z2==F(3,2)
    assert p1+gain**2/residual_noise==info
    assert u1+gain*z2/residual_noise==eta
    assert F(1,4)+1+1==F(9,4) and F(4,9)<variance
    print("PASS sequential noise whitening vs unjustified independent update")
    assert dot(k,(F(0),F(0)))==0
    assert dot(k,(F(1),F(0)))==F(8,19)!=F(4,5)
    assert dot(k,C)==F(64,19) and F(64,19)+variance==4
    assert 4-dot(k,C)==variance
    assert dot(k,(F(2),F(1)))==mean
    assert F(4,5)>variance
    print("PASS observations change conditional mean, not covariance in this model")
    same=((F(5),F(5)),(F(5),F(5)))
    try:solve2(same,C)
    except ValueError:pass
    else:raise AssertionError("duplicated singular information accepted")
    assert 1/(F(1,4)+1)==F(4,5)
    print("PASS duplicate observation has one update, not two")
if __name__=="__main__":
    run()

