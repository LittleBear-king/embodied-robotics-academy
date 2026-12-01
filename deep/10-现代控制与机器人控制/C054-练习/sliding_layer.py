"""Exact endpoint evidence and finite synthetic chattering proxies."""
from fractions import Fraction as F
from itertools import product
import math
import sys
import unittest

K=F(2)
PHI=F(1,5)
D=F(1,2)
B=PHI*D/K


def sgn(s):
    return (s>0)-(s<0)


def act(s,kind):
    ratio=s/PHI
    if kind=="sign":
        return -K*sgn(s)
    if kind=="sat":
        return -K*max(-1,min(1,ratio))
    raise ValueError("unknown relay")


def rollout(s,kind,dt,dist):
    ps=[s]; us=[]
    for d in dist:
        u=act(s,kind)
        us.append(u); s+=dt*(u+d); ps.append(s)
    return ps,us


def total_variation(xs):
    return sum(abs(b-a) for a,b in zip(xs,xs[1:]))


def continuous_witness(s0,t,d):
    """Exact positive-side trajectory for fixed positive d<K and s0>=PHI."""
    t1=float((s0-PHI)/(K-d))
    if t<=t1:
        return float(s0)-(float(K-d))*t
    b=float(PHI*d/K)
    return b+(float(PHI)-b)*math.exp(-float(K/PHI)*(t-t1))


class Evidence(unittest.TestCase):
    def test_boundary_vector_field_and_tight_ultimate_limit(self):
        for d in (-D,D):
            self.assertLess(act(PHI,"sat")+d,0)
            self.assertGreater(act(-PHI,"sat")+d,0)
            self.assertLessEqual(act(B,"sat")+d,0)
            self.assertGreaterEqual(act(-B,"sat")+d,0)
        self.assertEqual(act(B,"sat")+D,0)
        self.assertAlmostEqual(continuous_witness(F(7,10),4,D),.05,places=10)

    def test_independently_spliced_continuous_solution(self):
        s0=F(7,10)
        entry=(s0-PHI)/(K-D)
        self.assertEqual(entry,F(1,3))
        self.assertAlmostEqual(continuous_witness(s0,float(entry),D),.2)
        t=float(entry)+.1
        expect=.05+.15/math.e
        self.assertAlmostEqual(continuous_witness(s0,t,D),expect)

    def test_sign_pair_vs_sat_total_variation(self):
        dt=F(2,25)
        init=F(3,100)
        ps,us=rollout(init,"sign",dt,[F(0)]*10)
        soft,su=rollout(init,"sat",dt,[F(0)]*10)
        self.assertEqual(ps[:5],[init,F(-13,100),init,F(-13,100),init])
        self.assertEqual(total_variation(us),36)
        self.assertEqual(soft[-1],init*F(1,5)**10)
        self.assertLess(total_variation(su),F(3,10))

    def test_layer_under_all_endpoint_words(self):
        for d in product((-D,D),repeat=5):
            ss,_=rollout(B,"sat",F(2,25),d)
            self.assertTrue(all(abs(s)<=B for s in ss))

    def test_sample_large_step_two_cycle_despite_continuous_stability(self):
        init=F(3,100)
        xs,_=rollout(init,"sat",F(1,5),[0,0])
        self.assertEqual(xs,[init,-init,init])


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for name in ("sign","sat"):
            p,u=rollout(F(3,100),name,F(2,25),[0]*10)
            print(name,"states",p[:5],"TV",total_variation(u))
        print("inner ultimate bound",B)
    else:
        unittest.main()
