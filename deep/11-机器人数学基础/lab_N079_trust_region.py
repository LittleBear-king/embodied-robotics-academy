from fractions import Fraction as Q
from itertools import product


def f(x,y):
    return x*x-y*y+y**4


def gy(y):
    return -2*y+4*y**3


def hyy(y):
    return -2+12*y*y


def model(y, dx, dy):
    return f(0,y)+gy(y)*dy+dx*dx+hyy(y)*dy*dy/2


def main():
    y=Q(1,4)
    p=-gy(y)/hyy(y)
    assert (gy(y),hyy(y),p,y+p)==(Q(-7,16),Q(-5,4),Q(-7,20),Q(-1,10))
    assert gy(y)*p==Q(49,320) and f(0,y+p)>f(0,y)
    print("PASS exact indefinite Newton direction ascends and actual cost increases")
    delta=Q(1,8)
    actual=f(0,y)-f(0,y+delta)
    pred=model(y,0,0)-model(y,0,delta)
    assert (actual,pred,actual/pred)==(Q(255,4096),Q(33,512),Q(85,88))
    vals=(0,delta,-delta,delta/2,-delta/2)
    assert min((model(y,a,b),a,b) for a,b in product(vals,repeat=2)
               if a*a+b*b<=delta*delta)==(model(y,0,delta),0,delta)
    assert model(y,0,delta)<model(y,0,-delta)
    print("PASS trust radius endpoint and independent quartic actual versus predicted ratio")
    delta=Q(2)
    assert f(0,y)-f(0,y+delta)<0<model(y,0,0)-model(y,0,delta)
    print("PASS over-wide trust radius gives bad agreement and must reject")
    shifted=-gy(y)/(hyy(y)+2)
    assert shifted==Q(7,12) and gy(y)*shifted<0
    assert f(0,y+shifted)==Q(-275,1296)<f(0,y)
    print("PASS shifted Hessian makes a descent direction without declaring model globally convex")
    s=Q(1,8)
    bad=gy(y+s)-gy(y)
    good=gy(Q(3,4)+s)-gy(Q(3,4))
    assert bad==Q(-13,128) and s*bad<0
    assert s*good>0
    scalar_bfgs=lambda b,d: b-(b*s)**2/(b*s*s)+d*d/(s*d)
    assert scalar_bfgs(Q(1),bad)==bad/s<0
    assert scalar_bfgs(Q(1),good)==good/s>0
    print("PASS secant curvature sign gate for quasi-Newton update")
    assert gy(Q(0))==0 and hyy(Q(0))<0
    assert model(Q(0),0,Q(1,8))==model(Q(0),0,Q(-1,8))<model(Q(0),0,0)
    assert f(0,Q(1,8))<f(0,0)
    for yy in (Q(-1,2),Q(0),Q(1,4),Q(3,4)):
        dd=Q(1,8)
        assert f(0,yy+dd)-model(yy,0,dd)==4*yy*dd**3+dd**4
    print("PASS zero gradient can hide negative curvature; exact independent Taylor remainder")


if __name__=="__main__":
    main()

