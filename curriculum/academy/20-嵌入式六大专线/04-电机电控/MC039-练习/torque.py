"""Pure synthetic direction contracts; no external state or device access."""
from fractions import Fraction as F
from itertools import product
import unittest


def torque(flux,current,k=1,hand=1):
    if (len(flux)!=2 or len(current)!=2
        or any(type(v) not in (F,int) for v in (*flux,*current,k))
        or k<=0 or type(hand) is not int or hand not in (-1,1)):
        raise ValueError("contract")
    d,q=flux
    i,j=current
    return hand*k*(d*j-q*i)


def spin(v,n):
    a,b=v
    for _ in range(n%4):
        a,b=-b,a
    return a,b


class Lab(unittest.TestCase):
    def test_gold(self):
        f=(3,0)
        self.assertEqual(torque(f,(4,2),2),12)
        self.assertEqual(torque(f,(4,-2),2),-12)
        self.assertEqual(torque(f,(-4,0),2),0)
        self.assertEqual(torque((3,1),(4,1),2),-2)
        self.assertEqual(torque((-3,0),(4,2),2),-12)
        self.assertEqual(torque((3,0),(4,-2),2,-1),12)
        for values in (((3,0),(4,2),0,1), ((3,0),(4,2),1,0),
                       ((3,0),(4,2),1,True), ((3,),(4,2),1,1),
                       ((3,0),(False,2),1,1)):
            with self.assertRaises(ValueError):
                torque(*values)

    def test_independent_perp_and_chart_changes(self):
        n=0
        for x,y,u,v in product(range(-3,4),repeat=4):
            f,c=(x,y),(u,v)
            normal=(-y,x)
            ref=sum(a*b for a,b in zip(normal,c))
            self.assertEqual(torque(f,c),ref)
            for t in range(4):
                self.assertEqual(torque(spin(f,t),spin(c,t)),ref)
            self.assertEqual(torque((x,-y),(u,-v),hand=-1),ref)
            self.assertEqual(torque((x,-y),(u,-v)), -ref)
            self.assertEqual(torque(c,f),-ref)
            n+=1
        self.assertEqual(n,2401)

    def test_mechanical_power_sign_separate(self):
        for current,speed in product((-2,0,2),repeat=2):
            t=torque((3,0),(1,current),2)
            self.assertEqual(t,6*current)
            self.assertEqual(t*speed,6*current*speed)
            self.assertEqual((-t)*(-speed),t*speed)


if __name__ == "__main__":
    unittest.main()
