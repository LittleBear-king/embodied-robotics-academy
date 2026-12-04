"""Exact synthetic TRPO direction and conservative KL acceptance; stdlib only."""
from fractions import Fraction as F

P=(F(1,2),F(1,20))
W=(F(1,2),F(1,2))
G=(F(1,5),F(-8,19))
DELTA=F(7,380)
ZERO=F(0)

def dot(x,y):
    if len(x)!=len(y): raise ValueError("dimension mismatch")
    return sum((a*b for a,b in zip(x,y)),ZERO)

def Hprod(v):
    return tuple(w*z/(p*(1-p)) for p,w,z in zip(P,W,v))

def analytic():
    diag=Hprod((1,1))
    return tuple(g/h for g,h in zip(G,diag))

def cg(matvec,b,n):
    x=tuple(ZERO for _ in b); r=b; p=r
    trace=[]
    for _ in range(n):
        u=matvec(p); rr=dot(r,r)
        if not rr: break
        curvature=dot(p,u)
        if curvature<=0:raise ValueError("positive curvature required")
        alpha=rr/curvature
        x=tuple(a+alpha*z for a,z in zip(x,p))
        r2=tuple(a-alpha*z for a,z in zip(r,u))
        trace.append(dot(r2,r2))
        beta=trace[-1]/rr
        p=tuple(a+beta*z for a,z in zip(r2,p));r=r2
    return x,trace

def qstep(d):
    return tuple(p+z for p,z in zip(P,d))

def log_bounds(x,n=40):
    if x<=0 or n<1:raise ValueError("log input or order")
    t=(x-1)/(x+1)
    center=2*sum((t**(2*k+1)/(2*k+1) for k in range(n)),ZERO)
    bound=2*abs(t)**(2*n+1)/((2*n+1)*(1-t*t))
    return center-bound,center+bound

def exact_kl_bounds(d,n=40):
    q=qstep(d)
    if not all(0<x<1 for x in q):raise ValueError("candidate outside supported open interval")
    L=U=ZERO
    for p,v,w in zip(P,q,W):
        for a,b in ((p,v),(1-p,1-v)):
            l,u=log_bounds(a/b,n)
            L+=w*a*l;U+=w*a*u
    return L,U

def decision(d,delta=DELTA,n=40):
    if delta<=0:raise ValueError("positive radius required")
    if not all(0<x<1 for x in qstep(d)): return "invalid-domain",None
    if dot(G,d)<=0:return "no-surrogate-improvement",None
    l,u=exact_kl_bounds(d,n)
    if l>delta: return "reject-kl",(l,u)
    if u<=delta: return "accept",(l,u)
    return "undecided-kl",(l,u)

def try_steps(d,scales,delta=DELTA):
    for a in scales:
        if not 0<a<=1:raise ValueError("invalid shrinkage")
        s=tuple(v*a for v in d)
        tag,b=decision(s,delta)
        yield a,tag,b
        if tag=="accept":break

def J(alpha,beta,c):
    return alpha*beta+(1-alpha)*c

def occupancy_counterexample():
    a,b,c=F(1,2),F(1,2),F(7,20)
    da,db=F(1,5),F(-1,20)
    return ((b-c)*da+a*db,J(a+da,b+db,c)-J(a,b,c),da*db)

def main():
    d,r=cg(Hprod,G,2)
    print("P",*P,"Fdiag",*Hprod((1,1)),"g",*G)
    print("CG residual squared",*r,"direction",*d)
    print("quadratic KL",dot(d,Hprod(d))/2,"linear improve",dot(G,d),"radius",DELTA)
    for a,tag,interval in try_steps(d,(F(1),F(1,2),F(1,4))):
        print("trial",a,tag,*(f"{float(x):.9f}" for x in interval or ()))
    print("surrogate gain, realized gain, visitation term",*occupancy_counterexample())
if __name__=='__main__':main()
