import argparse
import itertools
import json
from fractions import Fraction as F


def require(condition, label):
    if not condition:
        raise ValueError(label)


def h(c, s, tx, ty):
    require(c*c+s*s == 1, "invalid planar rotation")
    return ((c,-s,tx),(s,c,ty),(0,0,1))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mul(a,b):
    return tuple(tuple(dot(r,c) for c in zip(*b)) for r in a)


def apply(a,v):
    require(len(v) == 3 and v[2] in (0,1), "unsupported planar representative")
    return tuple(dot(r,v) for r in a)


def link(left,right):
    ldst, lsrc, lm = left
    rdst, rsrc, rm = right
    require(lsrc == rdst, "frame mismatch")
    return ldst,rsrc,mul(lm,rm)


def invert(a):
    (c,ns,x),(s,cc,y),bottom = a
    require(bottom == (0,0,1) and c == cc and ns == -s, "unsupported matrix")
    return h(c,-s,-c*x-s*y,s*x-c*y)


def cardinal(k,x,y):
    return ((x,y),(-y,x),(-x,-y),(y,-x))[k%4]


def rational(v):
    return [str(F(x)) for x in v]


def run():
    a = h(0,1,4,-1)
    b = h(F(3,5),F(-4,5),2,1)
    p, d = (3,-1,1),(3,-1,0)
    c = link(("map","body",a),("body","sensor",b))[2]
    body = apply(b,p)
    point, difference = apply(c,p),apply(c,d)
    require(body == (3,-2,1) and point == (6,2,1) and difference == (3,1,0),
            "independent geometry")
    require(point == apply(a,body) and apply(invert(c),point) == p,"closure")
    require(mul(invert(c),c) == mul(c,invert(c)) == h(1,0,0,0),"two-sided inverse")
    wrong = apply(mul(b,a),p)
    require(wrong == (F(33,5),F(-9,5),1) and wrong != point,"reverse order witness")
    require(tuple(point[i]-difference[i] for i in range(2))==(3,1),"wrong weight witness")
    cases = 0
    for k,x,y,tx,ty,w in itertools.product(range(4),range(-2,3),range(-2,3),
                                             range(-1,2),range(-1,2),(0,1)):
        c0,s0 = ((1,0),(0,1),(-1,0),(0,-1))[k]
        m = h(c0,s0,tx,ty)
        z = cardinal(k,x,y)
        out = apply(m,(x,y,w))
        require(out == (z[0]+tx*w,z[1]+ty*w,w),"independent grid")
        require(apply(invert(m),out) == (x,y,w),"grid inverse")
        cases+=1
    failures = (
        (lambda: link(("body","sensor",b),("map","body",a)), "frame mismatch"),
        (lambda: apply(c,(3,-1,2)), "unsupported planar representative"),
        (lambda: h(1,1,0,0), "invalid planar rotation"),
    )
    for case,expected in failures:
        try:
            case()
        except ValueError as exc:
            require(str(exc) == expected, "wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"body":rational(body),"map":rational(point),"direction":rational(difference),
            "reverse":rational(wrong),"translation":rational((c[0][2],c[1][2])),
            "grid":cases,"rejects":len(failures),"real_motion":False,"unit_xy":"m"}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true",required=True)
    parser.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
