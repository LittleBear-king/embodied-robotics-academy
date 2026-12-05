from fractions import Fraction as F
from pathlib import Path
import json

I=((1,0,0),(0,1,0),(0,0,1))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def tr(a):
    return tuple(zip(*a))


def mul(a,b):
    return tuple(tuple(dot(row,col) for col in tr(b)) for row in a)


def mv(a,b):
    return tuple(dot(row,b) for row in a)


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))


def vec(a):
    if len(a)!=3:
        raise ValueError("expected three coordinates")
    return tuple(map(F,a))


def frame(card):
    r=tuple(map(vec,card["axes"]))
    p=vec(card["origin"])
    if len(r)!=3 or mul(r,tr(r))!=I:
        raise ValueError("invalid classroom orthogonal frame")
    if any(x not in (-1,0,1) for row in r for x in row):
        raise ValueError("only signed coordinate permutations are used")
    a,b,c=r
    signed=dot(a,(b[1]*c[2]-b[2]*c[1],b[2]*c[0]-b[0]*c[2],b[0]*c[1]-b[1]*c[0]))
    if signed!=1:
        raise ValueError("mirror is not a classroom rotation")
    return r,p


def chain(a,b):
    r,p=a
    s,q=b
    return mul(r,s),plus(p,mv(r,q))


def dyadic(d):
    z=dot(d,d)
    return tuple(tuple((z if i==j else 0)-d[i]*d[j] for j in range(3)) for i in range(3))


def estimate(placement,rows,scale):
    scale=F(scale)
    if scale<=0 or not rows:
        raise ValueError("invalid classroom scale or empty sample")
    masses=[(F(m),tuple(scale*x for x in vec(p))) for m,p in rows]
    if any(m<=0 for m,_ in masses):
        raise ValueError("nonpositive classroom mass")
    total=sum(m for m,_ in masses)
    center=tuple(sum(m*p[i] for m,p in masses)/total for i in range(3))
    tensors=[(m,dyadic(tuple(p[i]-center[i] for i in range(3)))) for m,p in masses]
    local=tuple(tuple(sum(m*T[i][j] for m,T in tensors) for j in range(3)) for i in range(3))
    R,p=placement
    c=plus(mv(R,center),p)
    com=mul(mul(R,local),tr(R))
    d=dyadic(c)
    origin=tuple(tuple(com[i][j]+total*d[i][j] for j in range(3)) for i in range(3))
    return total,c,com,origin


def report(src):
    outer=frame(src["outer"])
    wheel=chain(outer,frame(src["wheel"]))
    camera=chain(outer,frame(src["camera"]))
    total,c,com,origin=estimate(wheel,src["masses"],src["scale"])
    return dict(wheel_point=wheel[1],wheel_axis=mv(wheel[0],(1,0,0)),
                wheel_zero=mv(wheel[0],(0,1,0)),camera_point=camera[1],
                camera_forward=mv(camera[0],(0,0,1)),camera_up=mv(camera[0],(0,-1,0)),
                mass=total,center=c,inertia_com=com,inertia_origin=origin)


if __name__=="__main__":
    card=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(report(card),sort_keys=True,default=str))
