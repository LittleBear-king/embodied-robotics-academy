import argparse
import itertools
import json
from fractions import Fraction as Q


def require(condition, name):
    if not condition:
        raise ValueError(name)


def rot(c, s):
    require(c*c+s*s == 1, "non-unit coefficients")
    return ((c, -s), (s, c))


def apply(matrix, point):
    return tuple(sum(v*p for v, p in zip(row, point)) for row in matrix)


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def transpose(m):
    return tuple(zip(*m))


def product(a, b):
    return transpose(tuple(apply(a, c) for c in transpose(b)))


def fast_quarter(k, p):
    x, y = p
    return ((x,y),(-y,x),(-x,-y),(y,-x))[k%4]


def determinant(m):
    return m[0][0]*m[1][1]-m[0][1]*m[1][0]


def encode(p):
    return [str(Q(x)) for x in p]


def report():
    a, b = rot(Q(3,5), Q(4,5)), rot(0,1)
    at, bt, p = (2,-1), (1,2), (2,1)
    pb = add(apply(b,p),bt)
    pa = add(apply(a,pb),at)
    combined = product(a,b)
    direct = add(apply(combined,p),add(apply(a,bt),at))
    inverse = apply(transpose(b),sub(apply(transpose(a),sub(pa,at)),bt))
    require(pb==(0,4) and pa==(Q(-6,5),Q(7,5)), "independent exact anchor")
    require(pa==direct and p==inverse and determinant(combined)==1, "closure")
    wrong = add(apply(transpose(a),pb),at)
    require(wrong==(Q(26,5),Q(7,5)) and wrong!=pa, "wrong sign")
    mirror = ((1,0),(0,-1))
    require(determinant(mirror)==-1 and apply(mirror,(0,1))==(0,-1),
            "mirror witness")
    tests = 0
    for k, x, y in itertools.product(range(-4,5),range(-5,6),range(-5,6)):
        c, s = ((1,0),(0,1),(-1,0),(0,-1))[k%4]
        transformed = apply(rot(c,s),(x,y))
        require(transformed==fast_quarter(k,(x,y)), "independent coordinate table")
        require(apply(transpose(rot(c,s)),transformed)==(x,y), "inverse")
        tests += 1
    return {"body": encode(pb), "map": encode(pa), "inverse": encode(inverse),
            "wrong_sign": encode(wrong), "wrong_minus_correct": encode(sub(wrong,pa)),
            "mirror_det": -1, "grid": tests, "real_motion": False, "length_unit": "m"}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true",required=True)
    parser.parse_args()
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
