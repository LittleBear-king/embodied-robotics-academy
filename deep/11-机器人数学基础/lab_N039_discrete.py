"""Synthetic discrete linear recurrence; exact rationals, no devices."""
from fractions import Fraction as Q
import unittest


A=((Q(1,2),Q(3)),(Q(0),Q(1,3)))
XSTAR=(Q(2),Q(-1))
B=(Q(4),Q(-2,3))


def mul(a,x):
    return tuple(sum(v*w for v,w in zip(row,x)) for row in a)


def combine(x,y,scale=1):
    return tuple(a+scale*b for a,b in zip(x,y))


def run(a,x,n,b=(0,0)):
    data=[tuple(map(Q,x))]
    for _ in range(n):
        data.append(combine(mul(a,data[-1]),b))
    return tuple(data)


def scalar(r,x,target=Q(1)):
    return target+r*(x-target)


class Lab(unittest.TestCase):
    def test_affine_offset_shift_equals_homogeneous_closed_form(self):
        self.assertEqual(combine(mul(A,XSTAR),B),XSTAR)
        data=run(A,(2,0),8,B)
        for n,x in enumerate(data):
            expected=18*(Q(1,2)**n-Q(1,3)**n),Q(1,3)**n
            self.assertEqual(combine(x,XSTAR,-1),expected)
        self.assertEqual(data[1],(5,Q(-2,3)))

    def test_stable_spectrum_can_have_transient_amplification(self):
        path=run(A,(0,1),8)
        self.assertEqual(path[1],(3,Q(1,3)))
        self.assertEqual(path[2],(Q(5,2),Q(1,9)))
        self.assertGreater(max(map(abs,path[1])),max(map(abs,path[0])))
        self.assertLess(max(map(abs,path[-1])),Q(1,10))

    def test_unit_circle_rotation_and_jordan_not_same(self):
        rotation=((0,-1),(1,0))
        j=((1,1),(0,1))
        u=run(rotation,(0,1),8)
        self.assertEqual(u[4],u[0])
        self.assertTrue(all(a*a+b*b==1 for a,b in u))
        self.assertEqual(run(j,(0,1),8),tuple((i,1) for i in range(9)))

    def test_one_converging_trajectory_does_not_certify_system(self):
        d=((Q(3,2),0),(0,Q(1,2)))
        self.assertEqual(run(d,(0,1),5)[-1],(0,Q(1,32)))
        self.assertEqual(run(d,(Q(1,100),1),5)[-1],(Q(243,3200),Q(1,32)))

    def test_coarsening_map_and_euler_must_not_be_confused(self):
        u=Q(1)
        x=Q(1,5)
        half=Q(1,2)
        exact_two=scalar(half,scalar(half,x,u),u)
        self.assertEqual(exact_two,scalar(Q(1,4),x,u))
        self.assertNotEqual(exact_two,scalar(half,x,u))
        # Explicit Euler with tau=1; twice the h=1/2 map vs one h=1 map.
        self.assertNotEqual(exact_two,scalar(1-Q(1),x,u))
        self.assertEqual(scalar(1-Q(1),x,u),u)
        self.assertGreater(abs(1-Q(3)),1)

    def test_zero_pole_negative_pole_and_fixed_point_exceptions(self):
        x=Q(1,5)
        self.assertEqual(scalar(0,x),1)
        self.assertGreater(scalar(Q(-1,2),x),1)
        self.assertLess(scalar(Q(-1,2),scalar(Q(-1,2),x)),1)
        self.assertEqual(run(((1,0),(0,1)),(0,0),2,(1,0)),
                         ((0,0),(1,0),(2,0)))
        self.assertEqual(run(((1,0),(0,1)),(9,-5),2),((9,-5),)*3)


if __name__=="__main__":
    print("synthetic spectrum",A[0][0],A[1][1],"equilibrium",XSTAR,
          "initial transient",run(A,(0,1),3),"unit-circle Jordan",
          run(((1,1),(0,1)),(0,1),4),flush=True)
    unittest.main(verbosity=2)
