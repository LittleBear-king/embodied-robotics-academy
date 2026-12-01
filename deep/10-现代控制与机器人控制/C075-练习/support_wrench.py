"""Synthetic planar centroidal wrench and support counterexamples."""
from math import isfinite
import sys
import unittest

LEFT, RIGHT = -.2,.2
MASS, GRAVITY=5.,10.
H=.4


def demand(cx,ax,az,hdot,mu=.5):
    fn=MASS*(GRAVITY+az)
    ft=MASS*ax
    if not all(isfinite(x) for x in (cx,ax,az,hdot,mu)) or mu<0:
        raise ValueError("finite data and nonnegative friction required")
    if fn<=0:
        return fn,ft,None,None,"no_loaded_support"
    p=cx+(hdot-H*ft)/fn
    right=fn*(p-LEFT)/(RIGHT-LEFT)
    left=fn-right
    status="feasible"
    if min(left,right)<-1e-12:
        status="outside_support"
    elif abs(ft)>mu*fn+1e-12:
        status="friction_exceeded"
    return fn,ft,p,(left,right),status


def independently_sum(cx,forces):
    fn=ft=torque=0.
    for x,(horizontal,vertical) in zip((LEFT,RIGHT),forces):
        fn+=vertical
        ft+=horizontal
        torque+=(x-cx)*vertical+H*horizontal
    return ft,fn-MASS*GRAVITY,torque


class Evidence(unittest.TestCase):
    def test_hand_wrench_and_dynamic_cop(self):
        n,f,p,loads,tag=demand(.1,4.,0.,0.)
        self.assertEqual(tag,"feasible")
        self.assertAlmostEqual(p,-.06)
        for actual,target in zip(loads,(32.5,17.5)):
            self.assertAlmostEqual(actual,target)
        witness=((13.,32.5),(7.,17.5))
        for actual,target in zip(independently_sum(.1,witness),(20.,0.,0.)):
            self.assertAlmostEqual(actual,target)

    def test_inside_projection_but_infeasible_contact_requirements(self):
        n,f,p,loads,tag=demand(.18,-3.,0.,0.)
        self.assertAlmostEqual(p,.3)
        self.assertEqual(tag,"outside_support")
        self.assertAlmostEqual(loads[0],-12.5)
        n,f,p,loads,tag=demand(.1,6.,0.,0.)
        self.assertAlmostEqual(p,-.14)
        self.assertTrue(all(x>=0 for x in loads))
        self.assertEqual(tag,"friction_exceeded")
        self.assertGreater(abs(f),.5*n)

    def test_outside_projection_but_instantaneous_dynamic_feasibility(self):
        n,f,p,loads,tag=demand(.24,2.,0.,0.)
        self.assertGreater(.24,RIGHT)
        self.assertAlmostEqual(p,.16)
        self.assertEqual(tag,"feasible")
        witness=((f*loads[0]/n,loads[0]),(f*loads[1]/n,loads[1]))
        for actual,target in zip(independently_sum(.24,witness),(10.,0.,0.)):
            self.assertAlmostEqual(actual,target)

    def test_angular_rate_and_vertical_demand(self):
        n,f,p,loads,tag=demand(.1,4.,2.,3.)
        self.assertEqual(n,60.)
        self.assertAlmostEqual(p,.1-5/60)
        self.assertEqual(tag,"feasible")
        witness=tuple((f*normal/n,normal) for normal in loads)
        for actual,target in zip(independently_sum(.1,witness),(20.,10.,3.)):
            self.assertAlmostEqual(actual,target)

    def test_zero_normal_is_not_a_cop(self):
        self.assertEqual(demand(.0,0.,-10.,0.),(0.,0.,None,None,"no_loaded_support"))
        for accel in (-11.,-10.):
            self.assertIsNone(demand(1.,2.,accel,3.)[2])
        with self.assertRaises(ValueError):
            demand(0.,0.,0.,0.,-.1)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for case in ((.1,4.,0.,0.),(.18,-3.,0.,0.),(.1,6.,0.,0.),(.24,2.,0.,0.)):
            print(case,demand(*case))
    else:
        unittest.main()
