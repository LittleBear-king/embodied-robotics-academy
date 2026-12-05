from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def polygon(xs):
    return tuple(tuple(map(F,p)) for p in xs)


def edges(poly):
    return zip(poly,poly[1:]+poly[:1])


def overlap(a,b):
    for poly in (a,b):
        for (x,y),(u,v) in edges(poly):
            dx,dy=u-x,v-y
            pa=[dy*i-dx*j for i,j in a]
            pb=[dy*i-dx*j for i,j in b]
            if max(pa)<min(pb) or max(pb)<min(pa):
                return False
    return True


def contains(poly,p):
    signs=[(u-x)*(p[1]-y)-(v-y)*(p[0]-x) for (x,y),(u,v) in edges(poly)]
    return min(signs)>=0 or max(signs)<=0


def box(i,j):
    return ((i,j),(i+1,j),(i+1,j+1),(i,j+1))


def check(size,raw_obstacle,raw_body):
    a,b=polygon(raw_obstacle),polygon(raw_body)
    if any(not (0<=x<=size[0] and 0<=y<=size[1]) for x,y in b):
        return {'state':'outside_domain'}
    center=[]
    cover=[]
    for i,j in product(range(size[0]),range(size[1])):
        if contains(a,(i+F(1,2),j+F(1,2))):
            center.append((i,j))
        if overlap(a,box(i,j)):
            cover.append((i,j))
    return {'state':'evaluated',
            'exact':overlap(a,b),
            'center_proxy':any(overlap(b,box(*ij)) for ij in center),
            'cover_proxy':any(overlap(b,box(*ij)) for ij in cover)}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({name:check(c['size'],c['obstacle'],poly) for name,poly in c['cases'].items()},sort_keys=True))
