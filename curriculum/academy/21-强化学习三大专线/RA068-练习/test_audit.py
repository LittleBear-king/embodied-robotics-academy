import math
import unittest
from audit import (dot,entropy,gibbs,objective,forward_kl,target,temperature_grads,rescale_entropy,
    TERMINAL,CONTINUING,TRUNCATED)

class Test(unittest.TestCase):
    def test_gibbs_golden(self):
        p,v=gibbs((0,math.log(3)),1)
        self.assertAlmostEqual(p[0],.25)
        self.assertAlmostEqual(p[1],.75)
        self.assertAlmostEqual(v,math.log(4))
        self.assertAlmostEqual(entropy(p),math.log(4)-.75*math.log(3))
        self.assertAlmostEqual(objective(p,(0,math.log(3)),1),math.log(4))
    def test_gap_by_independent_grid(self):
        q=(0,math.log(3));p,v=gibbs(q,1)
        top=(-math.inf,None)
        for i in range(201):
            x=i/200
            manual=math.log(3)*x
            for z in (x,1-x):
                if z:manual-=z*math.log(z)
            self.assertAlmostEqual(v-manual,forward_kl((1-x,x),p),places=13)
            if manual>top[0]:top=(manual,i)
        self.assertEqual(top[1],150)
    def test_extreme_and_shift(self):
        p,v=gibbs((0,math.log(3)),1)
        u,w=gibbs((1000,1000+math.log(3)),1)
        self.assertAlmostEqual(p[1],u[1],places=12)
        self.assertAlmostEqual(w-v,1000,places=10)
        with self.assertRaises(ValueError):gibbs((0,1),0)
    def test_target_mask_and_ordered_min(self):
        args=(1,.9)
        p=(.25,.75);q1=(4.,1.);q2=(2.,3.)
        h=math.log(4)-.75*math.log(3)
        expects=1+.9*(1.25+.4*h)
        self.assertEqual(target(*args,TERMINAL,.4),1)
        for kind in (CONTINUING,TRUNCATED):
            self.assertAlmostEqual(target(*args,kind,.4,p,q1,q2),expects)
        with self.assertRaises(ValueError):target(*args,'unknown',.4,p,q1,q2)
        with self.assertRaises(ValueError):target(*args,TRUNCATED,.4)
        p=(.5,.5)
        self.assertEqual(min(dot(p,(0,10)),dot(p,(10,0))),5)
        self.assertEqual(dot(p,(min(0,10),min(10,0))),0)
    def test_dual_temperature_gradient(self):
        beta=math.log(.4);step=1e-5
        for obs,expect in [(.25,-.25),(.5,0),(.75,.25)]:
            da,db=temperature_grads(beta,obs,.5)
            self.assertEqual(da,expect)
            j=lambda b:math.exp(b)*(obs-.5)
            self.assertAlmostEqual((j(beta+step)-j(beta-step))/(2*step),db,places=9)
            self.assertEqual(math.copysign(1,da),math.copysign(1,db))
    def test_entropy_coordinates(self):
        h=.25; t=.5
        self.assertAlmostEqual(rescale_entropy(h,3)-rescale_entropy(t,3),h-t)
        self.assertGreater(rescale_entropy(h,3)-t,0)
        self.assertLess(h-t,0)
        with self.assertRaises(ValueError):entropy((.4,.7))
        self.assertTrue(math.isinf(forward_kl((1,0),(0,1))))
if __name__=='__main__':unittest.main()
