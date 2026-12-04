"""RA065 exact paper experiments on 2D quadratics and small categorical policies."""
from fractions import Fraction as Q
from math import isqrt

ZERO=Q(0)
H=(Q(1),Q(9))
P=(Q(5),ZERO); R=(ZERO,Q(5,9))
ETA=Q(3,10)

def dot(x,y):
    if len(x)!=len(y):
        raise ValueError("dimension mismatch")
    return sum((a*b for a,b in zip(x,y)),ZERO)
def norm_sq(v):
    return dot(v,v)
def exact_norm(v):
    b=norm_sq(v)
    a,c=isqrt(b.numerator),isqrt(b.denominator)
    if a*a!=b.numerator or c*c!=b.denominator:
        raise ValueError("fixture only supports rational norms for clipping")
    return Q(a,c)
def grad(x):
    return tuple(h*v for h,v in zip(H,x))
def loss(x):
    return dot(x,grad(x))/2
def scaled(v,c):
    return tuple(c*z for z in v)
def clip(g, radius):
    if radius<=0:
        raise ValueError("radius must be positive")
    if norm_sq(g)<=radius**2:
        return g
    return scaled(g,radius/exact_norm(g))
def after(x,d):
    return tuple(a+b for a,b in zip(x,d))
def estimate_decrease(x,d):
    return -dot(grad(x),d)-dot(d,grad(d))/2
def sgd(x,rate,radius=None):
    g=grad(x); used=g if radius is None else clip(g,radius)
    return scaled(used,-rate)
def momentum(g,previous,rate,beta):
    if not 0<=beta<1:
        raise ValueError("invalid momentum")
    return scaled(after(g,scaled(previous,beta)),-rate)
def bernoulli(p,q):
    if not 0<p<1 or not 0<q<1:
        raise ValueError("probability out of scope")
    d=q-p
    return (q/p,(1-q)/(1-p),abs(d),d*d/(p*(1-p)))
def main():
    for label,x in [('shallow',P),('steep',R)]:
        for radius in (None,Q(3)):
            d=sgd(x,ETA,radius)
            print(label,'grad cap',radius,'norm^2',norm_sq(grad(x)),'step norm^2',norm_sq(d),'loss drop',loss(x)-loss(after(x,d)))
    g=(Q(3),Q(4))
    print('clip 3-4-5',clip(g,Q(2)))
    print('zero current gradient, momentum delta',momentum((ZERO,ZERO),(Q(3),Q(4)),Q(1,5),Q(1,2)))
    for p in (Q(1,2),Q(1,10)):
        print('policy',p,p+Q(1,10),'ratios,TV,local_Fisher_sq',*bernoulli(p,p+Q(1,10)))
if __name__=='__main__':
    main()
