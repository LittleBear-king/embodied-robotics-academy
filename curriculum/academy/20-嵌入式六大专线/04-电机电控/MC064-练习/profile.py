from fractions import Fraction as F
from itertools import product


def step(state,j,t):
    if t<0:
        raise ValueError('negative duration')
    t=F(t)
    j=F(j)
    x,v,a=map(F,state)
    return x+v*t+a*t*t/2+j*t*t*t/6, v+a*t+j*t*t/2, a+j*t


def at(q,h,j,origin=0):
    if h<=0 or not 0<=q<=4*h:
        raise ValueError('outside trajectory')
    state=(F(origin),F(0),F(0))
    q=F(q)
    h=F(h)
    for sign in (1,-1,-1,1):
        t=min(q,h)
        state=step(state,sign*j,t)
        q-=t
    return state


def reference(q,h,j,origin):
    # Convolution of a stepped jerk with time powers; no boundary state relay.
    u=q/h
    times=[max(F(0),u-k) for k in (0,1,3)]
    weights=(1,-2,2)
    def power(p):
        return sum(w*z**p for w,z in zip(weights,times))
    return origin+j*h**3*power(3)/6, j*h**2*power(2)/2, j*h*power(1)


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    expected=[(0,0,0),(F(1,6),F(1,2),1),(1,1,0),
              (F(11,6),F(1,2),-1),(2,0,0)]
    check([at(t,1,1) for t in range(5)],expected)
    check(at(F(1,2),1,1),(F(1,48),F(1,8),F(1,2)))
    check([at(t,1,-1,5) for t in range(5)],
          [(5-x,-v,-a) for x,v,a in expected])
    for q,h in ((-1,1),(5,1),(0,0)):
        try:
            at(q,h,1)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid domain accepted')
    for t in (F(1,4),F(5,4),F(3),F(4)):
        x,v,a=at(t,1,1)
        check(at(2*t,2,F(1,8)),(x,v/2,a/4))
        end=at(4-t,1,1)
        check(end,(2-x,v,-a))
    check(at(F(9,4),1,0,7),(7,0,0))
    n=0
    for h,j,x,k in product((F(1,2),F(1),F(2)),range(-3,4),range(-2,3),range(65)):
        q=F(k,16)*h
        check(at(q,h,j,x),reference(q,h,j,x))
        n+=1
    print('fixed rest-to-rest: distance 2, peak velocity 1, peak acceleration 1')
    print('independent power-sum checks:',n)
