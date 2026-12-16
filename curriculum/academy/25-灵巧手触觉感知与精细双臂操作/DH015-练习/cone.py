"""Pure study of a bounded planar zonotope and its separating certificate."""
import json
from itertools import product
from fractions import Fraction
import numpy as np
from scipy.optimize import linprog

G = ((1,0,1), (0,1,1))

def interval(b):
    x, y = map(Fraction, b)
    return max(0, x-1, y-1), min(1, x, y)

def support(direction):
    x, y = direction
    return max(0,x) + max(0,y) + max(0,x+y)

def check(ok, label):
    if not ok:
        raise RuntimeError(label)

def main():
    a = np.array(G, dtype=float)
    directions = ((1,0),(-1,0),(0,1),(0,-1),(1,-1),(-1,1))
    counts = [0, 0]
    for u,v in product(range(-1,6),repeat=2):
        b = (Fraction(u,2), Fraction(v,2))
        lo,hi = interval(b)
        feasible = lo<=hi
        valid = all(x*b[0]+y*b[1]<=support((x,y)) for x,y in directions)
        check(feasible == valid,'support enumeration')
        res = linprog([0,0,0], A_eq=a, b_eq=list(map(float,b)),
                      bounds=[(0,1)]*3, method='highs')
        check(res.status==(0 if feasible else 2),'feasibility classifier')
        if feasible:
            q = np.array([b[0]-lo,b[1]-lo,lo],dtype=float)
            check(np.max(np.abs(a@q-np.asarray(b,dtype=float)))==0,'exact endpoint residual')
            check(np.min(res.x)>=-1e-10 and np.max(res.x)<=1+1e-10,'numeric bounds')
            check(np.max(np.abs(a@res.x-np.asarray(b,dtype=float)))<=1e-10,'numeric residual')
        counts[int(feasible)] += 1
    for b,expected in [((0,0),(0,0)),((1,1),(0,1)),((2,2),(1,1)),
                       ((2,0),(1,0)),((Fraction(3,2),1),(Fraction(1,2),1))]:
        check(interval(b)==expected,'particular interval')
    check(support((1,-1))==1,'tight cut')
    print(json.dumps({'grid':49,'feasible':counts[1],'infeasible':counts[0],
                      'controls':6,'support_1_minus_1':1},sort_keys=True))

if __name__ == '__main__':
    main()
