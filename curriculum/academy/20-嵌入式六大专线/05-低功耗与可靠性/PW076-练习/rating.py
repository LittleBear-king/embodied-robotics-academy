"""Paper derating: no hardware, readings or vendor numbers."""
from itertools import product
from fractions import Fraction as F

def direct(t, p):
    return p <= (6 if t <= 2 else F(3,2)*(6-t))

def witness(t, p):
    return p <= 6 and 2*p+3*t <= 18

def assess(tl, th, pl, ph, valid):
    if not valid or not 0 <= tl <= th <= 6 or not 0 <= pl <= ph:
        return 'unknown'
    if direct(th, ph):
        return 'covered'
    if not direct(tl, pl):
        return 'excluded'
    return 'mixed'

def oracle(tl, th, pl, ph, valid):
    if not valid or not 0 <= tl <= th <= 6 or not 0 <= pl <= ph:
        return 'unknown'
    vals = {witness(t,p) for t in range(tl,th+1) for p in range(pl,ph+1)}
    return 'covered' if vals == {True} else 'excluded' if vals == {False} else 'mixed'

def main():
    anchors = [
        ((2,2,6,6,True),'covered'),
        ((3,3,5,5,True),'excluded'),
        ((2,4,3,3,True),'covered'),
        ((2,4,4,4,True),'mixed'),
        ((6,6,0,0,True),'covered'),
        ((6,7,0,0,True),'unknown'),
        ((1,2,2,3,False),'unknown'),
        ((3,1,1,1,True),'unknown'),
    ]
    for x, answer in anchors:
        if assess(*x) != answer or oracle(*x) != answer:
            raise RuntimeError((x,answer))
    count = 0
    for x in product(range(-1,8), range(-1,8), range(-1,8), range(-1,8), (False,True)):
        if assess(*x) != oracle(*x):
            raise RuntimeError(x)
        count += 1
    for t,p in product((F(i,4) for i in range(25)),(F(j,4) for j in range(29))):
        if direct(t,p) != witness(t,p):
            raise RuntimeError((t,p))
    print(f'anchors={len(anchors)} envelopes={count} fractional_points=725 no_io=true')
if __name__ == '__main__':
    main()
