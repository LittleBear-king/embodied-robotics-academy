"""Synthetic gauge symmetry and state/parameter identifiability witnesses."""
from fractions import Fraction as F
import math
import sys
import unittest

SIG=(0,1,-1)
BASE=(F(0),F(2),F(5)) # initial state, gain, measurement offset


def outputs(params,moves=SIG):
    x0,g,b=params
    return [g*(x0+m)+b for m in moves]


def shift(params,delta):
    x0,g,b=params
    return x0+delta,g,b-g*delta


def block(params,moves=SIG,anchor=None):
    x0,g,_=params
    rows=[(g,x0+m,F(1)) for m in moves]
    if anchor is not None:
        rows.append((anchor,F(0),F(0)))
    return rows


def mul(rows,v):
    return tuple(sum(a*b for a,b in zip(row,v,strict=True)) for row in rows)


def gram(rows):
    return tuple(tuple(sum(r[i]*r[j] for r in rows) for j in range(3))
                 for i in range(3))


def identifiable(pairs):
    (x1,y1),(x2,y2),*_=pairs
    if x1==x2:
        return None
    g=(y2-y1)/(x2-x1)
    return g,y1-g*x1


def with_anchor(pairs,relative_offset,anchor_value):
    g,p=identifiable(pairs)
    x0=anchor_value-relative_offset
    return x0,g,p-g*x0


class Evidence(unittest.TestCase):
    def test_exact_trajectory_equivalent_family_even_holdout(self):
        for shift_by in (F(-5),F(3),F(1,10000)):
            self.assertEqual(outputs(shift(BASE,shift_by),(-10,55,1)),
                             outputs(BASE,(-10,55,1)))
        self.assertEqual(outputs(shift(BASE,3)),[5,7,3])

    def test_independent_jacobian_gramian_eigenvectors(self):
        j=block(BASE)
        g=gram(j)
        for value,direction in ((0,(1,0,-2)),(2,(0,1,0)),(15,(2,0,1))):
            self.assertEqual(mul(g,direction),tuple(value*x for x in direction))
        self.assertEqual(mul(j,(1,0,-2)),(0,0,0))
        eps=F(1,100)
        for i,p in enumerate(BASE):
            high=list(BASE); low=list(BASE)
            high[i]=p+eps; low[i]=p-eps
            col=tuple((a-b)/(2*eps)
                      for a,b in zip(outputs(high),outputs(low),strict=True))
            self.assertEqual(col,tuple(r[i] for r in j))

    def test_reduced_fit_independent_absolute_anchor(self):
        moves=tuple(map(F,SIG))
        pairs=list(zip(moves,outputs(BASE)))
        self.assertEqual(identifiable(pairs),(2,5))
        self.assertEqual(with_anchor(pairs,F(1),F(1)),BASE)
        self.assertEqual(with_anchor(pairs,F(1),F(4)),shift(BASE,3))
        self.assertIsNone(identifiable([(F(0),F(5)),(F(0),F(5))]))

    def test_weak_anchor_changes_information_but_not_scale_alone(self):
        v=(1,0,-2)
        strong=block(BASE,anchor=F(1))
        weak=block(BASE,anchor=F(1,100))
        self.assertEqual(mul(strong,v),(0,0,0,1))
        self.assertEqual(mul(weak,v),(0,0,0,F(1,100)))
        self.assertLess(sum(float(x)**2 for x in mul(weak,v))/5,1e-4)

    def test_degenerate_gain_and_one_input_position(self):
        self.assertEqual(outputs((F(11),F(0),F(8))),[8]*3)
        states=[shift(BASE,s) for s in (F(3),F(-1))]
        self.assertNotEqual(states[0][0]+1,states[1][0]+1)
        self.assertEqual(outputs(states[0]),outputs(states[1]))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        print("same outputs",outputs(BASE),outputs(shift(BASE,3)))
        print("Gramian",gram(block(BASE)),"singular",(math.sqrt(15),math.sqrt(2),0))
        print("null",mul(block(BASE),(1,0,-2)),
              "anchor",mul(block(BASE,anchor=F(1)),(1,0,-2)))
    else:
        unittest.main()
