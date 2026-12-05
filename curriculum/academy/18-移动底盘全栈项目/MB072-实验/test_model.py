from fractions import Fraction as F
from itertools import accumulate,product
from unittest import TestCase
from model import report,curve,pick,sized,load


def arc_oracle(raw,L):
    p=[tuple(map(F,x)) for x in raw]
    rows=list(zip(p,p[1:]))
    lengths=[abs(b[0]-a[0])+abs(b[1]-a[1]) for a,b in rows]
    ends=list(accumulate(lengths,initial=0))
    target=min(F(L),ends[-1])
    for lo,hi,(a,b) in zip(ends,ends[1:],rows):
        if lo<hi and lo<=target<=hi:
            d=target-lo
            return target,tuple(x+((y>x)-(x>y))*d for x,y in zip(a,b))
    return target,p[-1]


def circle_oracle(p):
    x,y=p
    if x<=0:
        return None
    if y==0:
        return 0
    # At center y=0, squared distance to the target is positive
    # and distance to origin is zero. Their difference varies
    # affinely with center height; solve by the difference at 0, 1.
    diff=lambda c:x*x+(y-c)**2-c*c
    c=diff(0)/(diff(0)-diff(1))
    return 1/c


class Audit(TestCase):
    def test_frozen(self):
        c=load()
        args=[sized(v,1,1,5) for v in c['speed_labels']]
        self.assertEqual(args,[1,2,4,5])
        r=[report(c['path'],L) for L in args]
        self.assertEqual([x['point'] for x in r],[(1,0),(2,0),(3,1),(3,2)])
        self.assertEqual([x['curvature'] for x in r],[0,0,F(1,5),F(4,13)])
        self.assertEqual(curve((1,F(1,10))),F(20,101))
        self.assertEqual(curve((4,F(1,10))),F(20,1601))
        self.assertEqual(report(c['path'],9)['used'],7)
        self.assertEqual(report(c['path'],7)['curvature'],F(8,25))

    def test_independent_point_and_circle(self):
        for x,y,face,turn,L in product((0,1,3),(-2,0,1),(-1,1),(-2,1,4),
                                      map(F,('1/2',1,2,3,4,5,7,9))):
            p=[(x,y),(x+3*face,y),(x+3*face,y+turn)]
            use,expected=arc_oracle(p,L)
            out=report(p,L)
            self.assertEqual((out['used'],out['point']),(use,expected))
            self.assertEqual(out['curvature'],circle_oracle(expected))

    def test_scope(self):
        self.assertEqual(report([(0,0),(0,0)],1)['curvature'],None)
        self.assertEqual(report([(0,0),(0,0),(2,0)],1)['point'],(1,0))
        self.assertEqual(report([(0,0),(2,0)],sized(None,1,1,5)),{'state':'unknown_request'})
        with self.assertRaises(ValueError):
            pick([(0,0),(2,2)],1)
