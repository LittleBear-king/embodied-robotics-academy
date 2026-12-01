"""Offline pinhole worksheet; exact rational arithmetic."""
from fractions import Fraction as F

def project(x,y):
    z=2+x-y
    if z<=0:
        raise ValueError("non-positive depth")
    return 100*(1+x)/z,100*(1+y)/z

def linear(x,y):
    return 50+25*x+25*y,50-25*x+75*y

def error(x,y):
    return tuple(a-b for a,b in zip(project(x,y),linear(x,y),strict=True))

def domain_bound(rho):
    if not 0<=rho<1:
        raise ValueError("box does not ensure positive depth")
    return 100*rho**2/(1-rho)

def run():
    zero=F(0)
    assert project(zero,zero)==(50,50)
    for x,y in [(F(1,1000),F(0)),(F(0),F(1,1000)),(F(-1,1000),F(2,1000))]:
        plus,minus=project(x,y),project(-x,-y)
        central=tuple((a-b)/2 for a,b in zip(plus,minus,strict=True))
        target=tuple(a-50 for a in linear(x,y))
        assert max(abs(a-b) for a,b in zip(central,target,strict=True))<F(1,10**6)
    print("PASS hand Jacobian and independent central samples")
    rho=F(1,20)
    bound=domain_bound(rho)
    assert bound==F(5,19)<F(3,10)
    for i in range(-10,11):
        for j in range(-10,11):
            x,y=rho*i/10,rho*j/10
            assert max(map(abs,error(x,y)))<=bound
    assert max(map(abs,error(-rho,rho)))==bound
    print("PASS rigorous box bound, exact corner witness and grid regression")
    for h in [F(1,20),F(1,40),F(1,80)]:
        now=error(-h,h)[1]
        half=error(-h/2,h/2)[1]
        assert 4<now/half<F(21,5)
        assert error(h,h)==(0,0)
        assert now==100*h*h/(1-h)
    print("PASS scaled error trend and cancellation direction")
    h=F(1,10)
    assert project(-h,h)[1]-linear(-h,h)[1]>F(3,10)
    assert project(-F(9,10),F(9,10))[1]>5*linear(-F(9,10),F(9,10))[1]
    try:
        project(-F(1),F(1))
    except ValueError:
        pass
    else:
        raise AssertionError("zero depth was not refused")
    print("PASS domain guard and large-step false confidence")
    x,y=F(1,50),F(1,100)
    fixed_z=(50+50*x,50+50*y)
    exact=project(x,y)
    assert max(abs(a-b) for a,b in zip(exact,fixed_z,strict=True))>F(1,5)
    assert max(map(abs,error(x,y)))<F(1,100)
    print("PASS denominator dependence cannot be discarded")
    eps=F(1,100)
    for x,y in [(-rho,rho),(rho,rho),(rho,-rho),(zero,zero)]:
        delta=x-y
        approx2=tuple(50+(v-50)*(1-delta/2) for v in linear(x,y))
        assert max(abs(a-b) for a,b in zip(project(x,y),approx2,strict=True))<=domain_bound(rho)*rho
    assert domain_bound(eps)<domain_bound(rho)
    print("PASS second-order patch leaves a bounded cubic remainder")
if __name__=="__main__":
    run()

