"""Offline synthetic sensor calibration milestone; exact rational fixtures."""
from fractions import Fraction as F

def r(x,y): return 2*x, x*x+y*y-1
def j(x,y): return ((2,0),(2*x,2*y))
def loss(x,y): return sum(u*u for u in r(x,y))/F(2)
def grad(x,y):
    w=x*x+y*y-1
    return 4*x+2*x*w,2*y*w
def hess(x,y):
    w=x*x+y*y-1
    return 4+4*x*x+2*w,4*x*y,4*y*y+2*w

def diff(fun,x,y,axis,h):
    dx,dy=(h,0) if axis==0 else (0,h)
    return (fun(x+dx,y+dy)-fun(x-dx,y-dy))/(2*h)

def direct_hess(fun,x,y,h):
    f0=fun(x,y)
    return ((fun(x+h,y)-2*f0+fun(x-h,y))/h**2,
            (fun(x+h,y+h)-fun(x+h,y-h)-fun(x-h,y+h)+fun(x-h,y-h))/(4*h**2),
            (fun(x,y+h)-2*f0+fun(x,y-h))/h**2)

def run():
    x,y=F(3,10),F(2,5)
    h=F(1,20)
    assert r(x,y)==(F(3,5),-F(3,4))
    for k in [0,1]:
        for i in [0,1]:
            assert diff(lambda a,b:r(a,b)[i],x,y,k,h)==j(x,y)[i][k]
    print("PASS hand channels and independent residual value differences")
    assert grad(x,y)==(F(3,4),-F(3,5))
    assert hess(x,y)==(F(143,50),F(12,25),-F(43,50))
    for step in [h,h/2,h/4]:
        for k in [0,1]:
            coord=(x,y)[k]
            assert diff(loss,x,y,k,step)-grad(x,y)[k]==2*coord*step**2
        raw=direct_hess(loss,x,y,step)
        assert raw==tuple(v+e for v,e in zip(hess(x,y),(step**2,0,step**2),strict=True))
    print("PASS objective gradient and Hessian independent finite differences")
    assert grad(0,0)==(0,0) and hess(0,0)==(2,0,-2)
    assert j(0,0)==((2,0),(0,0))
    assert loss(h,0)>loss(0,0)>loss(0,h)
    assert loss(0,1)==0==loss(0,-1)
    assert hess(0,1)==(4,0,4)==hess(0,-1)
    print("PASS saddle versus two minima despite Gauss-Newton semidefinite model")
    for dx,dy in [(h,h),(h,0),(0,-h), (F(1,4),F(1,4))]:
        approximation=(2*x+2*dx,x*x+y*y-1+2*x*dx+2*y*dy)
        exact=r(x+dx,y+dy)
        assert exact[0]-approximation[0]==0
        assert exact[1]-approximation[1]==dx*dx+dy*dy
    assert 2*h*h<F(1,100)<2*F(1,4)**2
    print("PASS exact linearization radius witness and rejected large step")
    step=h
    x_step,y_step=F(3,10),F(2,5)
    assert loss(x_step-step*grad(x_step,y_step)[0],
                y_step-step*grad(x_step,y_step)[1])<loss(x_step,y_step)
    assert grad(0,0)==(0,0) and loss(0,h)<loss(0,0)
    for xx,yy in [(h,h),(2*h,4*h),(-h,-2*h)]:
        assert loss(xx,yy)-loss(0,yy)==(1+yy*yy)*xx*xx+xx**4/2
    print("PASS local descent, stationary trap and independent objective oracle")
    x,y=F(1,2),F(-1,2)
    mixed_units=lambda a,b:(100*r(a,b)[0],r(a,b)[1])
    normalized=lambda a,b:(mixed_units(a,b)[0]/100,mixed_units(a,b)[1])
    for k in [0,1]:
        for i in [0,1]:
            assert diff(lambda a,b:normalized(a,b)[i],x,y,k,h)==j(x,y)[i][k]
    mixed_loss=lambda a,b:sum(q*q for q in mixed_units(a,b))/2
    assert mixed_loss(x,y)>1000*loss(x,y)
    print("PASS change of displayed units is not a change of residual weight")
if __name__=="__main__":
    run()

