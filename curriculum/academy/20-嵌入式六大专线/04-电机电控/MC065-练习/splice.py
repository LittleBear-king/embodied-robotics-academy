from fractions import Fraction as F
from itertools import product


def coefficients(start,end,h):
    if h<=0:
        raise ValueError('nonpositive duration')
    x,v,a=map(F,start)
    X,V,A=map(F,end)
    h=F(h)
    p0,p1,p2=x,v*h,a*h*h/2
    d=X-p0-p1-p2
    e=V*h-p1-2*p2
    f=A*h*h-2*p2
    return (p0,p1,p2,10*d-4*e+f/2,-15*d+7*e-f,6*d-3*e+f/2)


def evaluate(start,end,h,t):
    if not 0<=t<=h:
        raise ValueError('outside segment')
    cs=coefficients(start,end,h)
    s=F(t)/h
    x=sum(c*s**i for i,c in enumerate(cs))
    v=sum(i*c*s**(i-1) for i,c in enumerate(cs) if i>=1)/h
    a=sum(i*(i-1)*c*s**(i-2) for i,c in enumerate(cs) if i>=2)/(h*h)
    return x,v,a


def reference(start,end,h,t):
    x,v,a=map(F,start)
    X,V,A=map(F,end)
    h=F(h)
    s=F(t)/h
    controls=[x,x+v*h/5,x+2*v*h/5+a*h*h/20,
              X-2*V*h/5+A*h*h/20,X-V*h/5,X]
    result=[]
    for n in (5,4,3):
        row=controls
        while len(row)>1:
            row=[(1-s)*u+s*w for u,w in zip(row,row[1:])]
        result.append(row[0])
        controls=[F(n,h)*(w-u) for u,w in zip(controls,controls[1:])]
    return tuple(result)


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    old=(3,2,1)
    target=(7,0,0)
    check(evaluate(old,target,2,0),old)
    check(evaluate(old,target,2,2),target)
    check(evaluate(old,target,2,1),(F(91,16),F(45,16),F(-7,4)))
    restarted=evaluate((3,0,0),target,2,0)
    check(restarted,(3,0,0))
    check(tuple(new-prev for new,prev in zip(restarted,old)),(0,-2,-1))
    split=F(3,4)
    carried=evaluate(old,target,2,split)
    for dt in (F(0),F(1,4),F(5,4)):
        check(evaluate(carried,target,2-split,dt),
              evaluate(old,target,2,split+dt))
    x,v,a=evaluate(old,target,2,1)
    check(evaluate((3,1,F(1,4)),target,4,2),(x,v/2,a/4))
    check(evaluate((0,0,0),(1,0,0),1,F(1,2)),(F(1,2),F(15,8),0))
    check(evaluate((0,1,0),(0,0,0),1,F(1,2))[:2],(F(5,32),F(-7,16)))
    for t,h in ((-1,1),(2,1),(0,0)):
        try:
            evaluate(old,target,h,t)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid segment accepted')
    n=0
    states=list(product((-1,0,1),repeat=3))
    for a,b,h,k in product(states,states,(F(1,2),F(1),F(3)),range(9)):
        t=h*k/8
        check(evaluate(a,b,h,t),reference(a,b,h,t))
        n+=1
    print('matched x/v/a at activation and ending; C0-only restart rejected by derivative check')
    print('independent Bernstein evaluations:',n)
