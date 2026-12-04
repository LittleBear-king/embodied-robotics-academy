"""Exact paper geometry only; there is no robot or controller interface."""
from fractions import Fraction
from dataclasses import dataclass

def vec(x):
    if type(x) is not tuple or len(x) != 3 or any(type(i) not in (int,Fraction) for i in x):
        raise ValueError("exact triple required")
    return tuple(map(Fraction,x))

def add(a,b):
    return tuple(x+y for x,y in zip(a,b))

def scale(k,a):
    return tuple(k*x for x in a)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def apply(m,v):
    return tuple(dot(row,v) for row in m)

def rotation(m):
    if type(m) is not tuple or len(m) != 3:
        raise ValueError("exact rotation triples required")
    a,b,c = tuple(map(vec,m))
    rows=(a,b,c)
    if any(dot(p,q) != int(i==j) for i,p in enumerate(rows) for j,q in enumerate(rows)):
        raise ValueError("not orthonormal")
    cross = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    if cross != c:
        raise ValueError("not a right-handed rotation")
    return rows

@dataclass(frozen=True)
class Keypoints:
    normal_base: tuple
    tcp: tuple
    flange: tuple
    rotation_base_tool: tuple

def keypoints(R_bp,t_bp,p_local,n_local,outward,R_bf,r_tool,approach,retreat):
    a,b = rotation(R_bp), rotation(R_bf)
    t,p,n,w,r = map(vec,(t_bp,p_local,n_local,outward,r_tool))
    if dot(n,n) != 1 or dot(n,w) <= 0:
        raise ValueError("unit outward tray normal required")
    if any(type(g) not in (int,Fraction) or g <= 0 for g in (approach,retreat)):
        raise ValueError("positive exact distances required")
    c = add(apply(a,p),t)
    normal = apply(a,n)
    points = (add(c,scale(approach,normal)), c, add(c,scale(retreat,normal)))
    offset = apply(b,r)
    flanges = tuple(add(point,scale(-1,offset)) for point in points)
    return Keypoints(normal,points,flanges,b)
