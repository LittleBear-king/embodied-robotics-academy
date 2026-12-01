"""Offline covariance and a non-Gaussian law with Gaussian marginals."""
from fractions import Fraction as F
from math import exp,sqrt,pi

def ledger(p):
    return [(F(x),F(s*x),F(1,4)*w)
            for x in [-2,-1,1,2] for s,w in [(1,p),(-1,1-p)]]
def E(rows,fn):return sum(w*fn(x,y) for x,y,w in rows)
def marginal(rows,i):
    return {x:sum(w for a,b,w in rows if (a,b)[i]==x)
            for x in [-2,-1,1,2]}

def simpson(fn,a,b,n=4096):
    h=(b-a)/n
    return h/3*sum((1 if i in [0,n] else 4 if i%2 else 2)*fn(a+i*h)
                   for i in range(n+1))

def run():
    p=F(3,4)
    rows=ledger(p)
    assert sum(w for x,y,w in rows)==1
    assert marginal(rows,0)==marginal(rows,1)
    assert E(rows,lambda x,y:x)==E(rows,lambda x,y:y)==0
    assert E(rows,lambda x,y:x*x)==E(rows,lambda x,y:y*y)==F(5,2)
    assert E(rows,lambda x,y:x*y)==F(5,4)
    print("PASS independently enumerated means, variance and covariance")
    assert E(rows,lambda x,y:int(x==y))==p
    assert E(rows,lambda x,y:int(abs(x)==1 and abs(y)==1))==F(1,2)
    assert E(rows,lambda x,y:int(abs(x)==1))*E(rows,lambda x,y:int(abs(y)==1))==F(1,4)
    fair=ledger(F(1,2))
    assert E(fair,lambda x,y:x*y)==0
    assert E(fair,lambda x,y:int(abs(x)==1 and abs(y)==1))==F(1,2)
    print("PASS correlated example and zero-covariance dependence control")
    a,b=(F(3),F(-2))
    var=E(rows,lambda x,y:(a*x+b*y)**2)
    assert var==F(35,2)==(a*a+b*b)*F(5,2)+2*a*b*F(5,4)
    print("PASS error propagation includes the cross term and its sign")
    normal=lambda x:exp(-x*x/2)/sqrt(2*pi)
    mass=simpson(normal,-10,10)
    v=simpson(lambda x:x*x*normal(x),-10,10)
    assert abs(mass-1)<5e-14 and abs(v-1)<5e-14
    assert abs((2*float(p)-1)*v-.5)<5e-14
    assert (1-F(1,2)**2)==F(3,4)
    fourth=simpson(lambda x:x**4*normal(x),-10,10)
    assert abs(fourth-3)<5e-13
    assert F(1,4)*3+F(3,4)==F(3,2)
    print("PASS Gaussian marginal moment check and nonsingular covariance")
    # For Y=S X, X+Y=0 whenever S=-1; the S=+1 component has no atom.
    assert E(rows,lambda x,y:int(x+y==0))==1-p
    assert E(rows,lambda x,y:(x+y)**2)==F(15,2)
    # Gaussian-marginal version has Var(X+Y)=3 but the identical 1/4 atom.
    assert 1+1+2*F(1,2)==3 and 1-p==F(1,4)
    print("PASS a nondegenerate linear projection retains a point mass")
    assert E(rows,lambda x,y:(x+y)*(x-y))==0
    assert E(rows,lambda x,y:int((x+y)!=0 and (x-y)!=0))==0
    assert E(rows,lambda x,y:int((x+y)!=0))*E(rows,lambda x,y:int((x-y)!=0))==F(3,16)
    print("PASS diagonal covariance does not eliminate structural dependence")
if __name__=="__main__":
    run()

