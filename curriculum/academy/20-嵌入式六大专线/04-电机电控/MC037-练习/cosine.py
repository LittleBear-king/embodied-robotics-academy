"""Synthetic angular lookup only; no device, interface, data or timing I/O."""
from fractions import Fraction as F
from math import isqrt,cos,radians,pi
import unittest


def table(scale):
    if type(scale) is not int or scale < 1:
        raise ValueError("positive integer scale")
    r=isqrt(scale*scale//2)
    s=r+(2*scale*scale >= (2*r+1)**2)
    return (scale,s,0,-s,-scale,-s,0,s)


def lookup(angle, scale):
    if type(angle) not in (int,F):
        raise ValueError("rational degrees")
    index=((F(angle)%360+F(45,2))//45)%8
    return index,F(table(scale)[index],scale)


def bin_supremum(scale):
    # A monotone cosine on each cell is extremal at the two endpoints.
    # The cells at 0 and 180 are split by an internal extremum.
    records=[]
    for k,code in enumerate(table(scale)):
        probes=[45*k-F(45,2), 45*k+F(45,2)]
        if k in (0,4):
            probes.append(45*k)
        for t in probes:
            records.append((abs(code/scale-cos(radians(t))),k,t))
    return max(records)


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(table(4),(4,3,0,-3,-4,-3,0,3))
        self.assertEqual(table(2),(2,1,0,-1,-2,-1,0,1))
        self.assertEqual(lookup(F(45,2),4),(1,F(3,4)))
        self.assertEqual(lookup(F(45,2)-F(1,100),4),(0,F(1)))
        self.assertEqual(lookup(-F(45,2),4),(0,F(1)))
        self.assertEqual(lookup(360,4),(0,F(1)))
        self.assertEqual(lookup(180,4),(4,F(-1)))
        for args in [(True,4),(0,0),(0,True),(1.5,4)]:
            with self.assertRaises(ValueError):
                lookup(*args)

    def test_independent_nearest_algebra(self):
        n=0
        for scale in (1,2,3,4,7,16,32,63):
            ref=[round(scale*cos(radians(k*45))) for k in range(8)]
            self.assertEqual(table(scale),tuple(ref))
            ceiling=bin_supremum(scale)[0]
            self.assertLessEqual(ceiling,pi/8+1/(2*scale))
            for j in range(-1440,1441):
                t=F(j,4)
                distances=[min((t-45*k)%360,(45*k-t)%360) for k in range(8)]
                distance=min(distances)
                k=next(k for k in range(8) if (45*k-t)%360 == distance) if (
                    distances.count(distance)>1) else distances.index(distance)
                i,val=lookup(t,scale)
                self.assertEqual((i,val),(k,F(ref[k],scale)))
                self.assertLessEqual(abs(float(val)-cos(radians(t))),ceiling+1e-12)
                n+=1
        self.assertEqual(n,23048)

    def test_boundary_supremum(self):
        s,k,t=bin_supremum(4)
        self.assertAlmostEqual(s,cos(radians(67.5)))
        # Approach the critical boundary from the bin that returns zero.
        for t in (F(135,2),F(135,2)+F(1,100)):
            self.assertEqual(lookup(t,4),(2,F(0)))
        self.assertAlmostEqual(bin_supremum(2)[0],cos(radians(22.5))-0.5)


if __name__ == "__main__":
    unittest.main()
