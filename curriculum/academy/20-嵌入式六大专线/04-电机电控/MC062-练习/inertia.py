from itertools import product
from math import expm1, isclose, isfinite, log


def sample(j,b,u,x,t):
    if not all(map(isfinite,(j,b,u,x,t))) or j<=0 or b<0 or t<0:
        raise ValueError('invalid plant or interval')
    if b==0:
        return x+u*t/j
    z=b*t/j
    factor=1 if z==0 else -expm1(-z)/z
    return x+((u-b*x)*t/j)*factor


def rk4(j,b,u,x,t,steps=120):
    h=t/steps
    def f(y):
        return (u-b*y)/j
    for _ in range(steps):
        a=f(x)
        c=f(x+h*a/2)
        d=f(x+h*c/2)
        e=f(x+h*d)
        x+=h*(a+2*c+2*d+e)/6
    return x


def close(got,want,tol=1e-6):
    if not isclose(got,want,abs_tol=tol,rel_tol=tol):
        raise AssertionError((got,want))


if __name__=='__main__':
    close(sample(2,1,4,0,0),0)
    close(sample(2,1,4,0,2*log(2)),2)
    close(sample(4,1,4,0,2*log(2)),4*(1-2**(-0.5)))
    close(sample(2,2,4,0,2*log(2)),1.5)
    close(sample(2,0,4,-1,2),3)
    close(sample(2,1,0,2,2*log(2)),1)
    close(sample(2,1,-4,2,2*log(2)),-1)
    close(sample(2,1,4,4,20),4)
    close(sample(2,1e-20,4,0,1),2)
    h=2*log(2)
    close(sample(2,1,0,sample(2,1,4,0,h),h),1)
    close(sample(2,1,4,0,2*h),3)
    close(sample(2,1,-4,1,h),-sample(2,1,4,-1,h))
    close(sample(2,1,-4,2,2*log(1.5)),0)
    for args in ((0,1,1,0,0),(2,-1,1,0,0),(2,1,1,0,-1),
                 (2,1,float('nan'),0,0)):
        try:
            sample(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid contract accepted')
    checked=0
    for j,b,u,x,t in product((1,2,4),(0,0.5,1,2),(-4,0,4),(-2,0,2),
                              (0,0.25,0.5,1,2)):
        actual=sample(j,b,u,x,t)
        close(actual,rk4(j,b,u,x,t))
        close(actual,sample(j,b,u,sample(j,b,u,x,t/3),2*t/3))
        checked+=1
    print('fixed: baseline half-response=2; more drag=1.5; zero drag=3; reverse=-1')
    print('independent RK4 and split checks per method:',checked)
