"""Fictional vectors only. No devices or physical calibration."""
import json
import itertools
from fractions import Fraction as Q
import numpy as np

def exact(x,y,n,mu):
    return n>=0 and x*x+y*y <= (mu*n)**2

def box_min(a,b):
    return 0 if a<=0<=b else min(abs(a),abs(b))

def interval(x,y,n,mu):
    if n[1]<0:
        return 'none'
    least = box_min(*x)**2 + box_min(*y)**2
    greatest = max(map(abs,x))**2 + max(map(abs,y))**2
    if least>(mu[1]*n[1])**2:
        return 'none'
    if n[0]>=0 and greatest<=(mu[0]*n[0])**2:
        return 'all'
    return 'mixed'

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    count=0
    for x,y,n,mu in itertools.product(range(-5,6),range(-5,6),range(-1,7),
                                        (Q(1,2),Q(1),Q(3,2))):
        radius=mu*n
        a=exact(x,y,n,mu)
        b= n>=0 and np.linalg.norm([x,y])<=float(radius)
        check(a==bool(b),'norm equivalence')
        if n>=0:
            if abs(x)+abs(y)<=radius:
                check(a,'inner polygon implication')
            if a:
                check(max(abs(x),abs(y))<=radius,'outer polygon implication')
        count+=1
    I=(Q(1),Q(1))
    cases=[
        (((3,3),(4,4),(5,5),I),'all'),
        (((3,3),(4,4),(-5,-5),I),'none'),
        (((1,1),(1,1),(1,1),I),'none'),
        (((-2,2),(-2,2),(0,0),I),'mixed'),
        (((-3,1),(-4,1),(5,5),I),'all'),
        (((1,1),(0,0),(-1,1),I),'mixed'),
        (((0,0),(0,0),(0,0),I),'all'),
        (((1,1),(0,0),(1,1),(Q(1,2),Q(3,2))),'mixed'),
    ]
    labels=[]
    for question,want in cases:
        got=interval(*question)
        check(got==want,'interval class')
        labels.append(got)
    print(json.dumps({'point_grid':count,'interval_controls':labels},sort_keys=True))

if __name__=='__main__':
    main()
