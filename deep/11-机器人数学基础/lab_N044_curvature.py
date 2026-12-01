"""Exact fixtures and finite-difference curvature tests, offline."""
from math import isclose, sqrt

def valley(x,y): return (x*x-1)**2 + y*y
def peak(x,y): return -2*(x+y)**2-(x-y)**2
def saddle(x,y): return (x+2*y)**2-y*y
def flat_up(x,y): return x*x+y**4
def flat_down(x,y): return x*x-y**4

def hessian_difference(f,p,h):
    x,y=p
    q=f(x,y)
    xx=(f(x+h,y)-2*q+f(x-h,y))/h**2
    yy=(f(x,y+h)-2*q+f(x,y-h))/h**2
    xy=(f(x+h,y+h)-f(x+h,y-h)-f(x-h,y+h)+f(x-h,y-h))/(4*h**2)
    return xx,xy,yy

def quadratic(h,d):
    a,b,c=h
    x,y=d
    return (a*x*x+2*b*x*y+c*y*y)/2

def eigenvalues(h):
    a,b,c=h
    w=sqrt((a-c)**2+4*b*b)
    return (a+c-w)/2,(a+c+w)/2

def check(a,b,tol=1e-9):
    assert isclose(a,b,rel_tol=0,abs_tol=tol),(a,b)

def run():
    at=[(-1,0),(0,0),(1,0)]
    want=[(8,0,2),(-4,0,2),(8,0,2)]
    for p,hh in zip(at,want,strict=True):
        x,y=p
        assert 4*x*(x*x-1)==2*y==0
        for actual,target in zip(hessian_difference(valley,p,.03125),hh,strict=True):
            assert abs(actual-target)<=2*.03125**2
    assert valley(-1,0)==valley(1,0)==0
    assert valley(.25,0)<valley(0,0)<valley(0,.25)
    print("PASS two minima and one saddle in one polynomial")
    hp=(-6,-2,-6)
    assert hessian_difference(peak,(0,0),.125)==hp
    assert eigenvalues(hp)==(-8,-4)
    for d in [(1,1),(1,-1),(1,0)]:
        assert peak(*d)==quadratic(hp,d)<0
    print("PASS rotated strict maximum with independent mixed difference")
    hs=(2,4,6)
    assert hessian_difference(saddle,(0,0),.125)==hs
    assert hs[0]>0 and hs[2]>0
    assert saddle(1,0)>0>saddle(-2,1)
    assert eigenvalues(hs)[0]<0<eigenvalues(hs)[1]
    print("PASS positive axes still permit a negative mixed direction")
    for h in [.125,.0625,.03125]:
        assert hessian_difference(flat_up,(0,0),h)==(2,0,2*h*h)
        assert hessian_difference(flat_down,(0,0),h)==(2,0,-2*h*h)
        assert flat_up(0,h)>0>flat_down(0,h)
    assert flat_down(.125,0)>0
    print("PASS same semidefinite Hessian, minimum versus saddle")
    p=(1.0,0.0)
    d=(1.0,-2.0)
    hh=(8,0,2)
    prediction=quadratic(hh,d)
    er=[]
    for h in [.125,.0625,.03125,.015625]:
        direct=valley(p[0]+h*d[0],p[1]+h*d[1])-valley(*p)
        error=direct-h*h*prediction
        check(error,4*h**3+h**4)
        er.append(error)
    assert all(7.9<a/b<8.2 for a,b in zip(er,er[1:]))
    print("PASS Hessian predicts second-order variation; cubic remainder")
    assert 4*.5*(.5**2-1)!=0
    assert eigenvalues((12*.5**2-4,0,2))[0]<0
    assert eigenvalues((12*2**2-4,0,2))[0]>0 and valley(2.01,0)>valley(2,0)
    assert valley(1.99,0)<valley(2,0)
    print("PASS Hessian sign is not a stationary-point substitute")
if __name__=="__main__":
    run()

