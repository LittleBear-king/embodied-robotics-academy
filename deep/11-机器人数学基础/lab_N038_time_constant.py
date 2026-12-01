"""First-order ODE/time constants using exact rational enclosures, offline."""
from fractions import Fraction as Q
from math import factorial
import unittest


X0=Q(1,5)
U=Q(1)


def exp_neg(q):
    q=Q(q)
    if q<0:
        raise ValueError("nonnegative normalized time required")
    n=max(1,-(-q.numerator//q.denominator))
    z=q/n
    p=sum((-1)**k*z**k/factorial(k) for k in range(16))
    return p**n,(p+z**16/factorial(16))**n


def enclosure(t,tau,init=X0,target=U):
    t,tau=Q(t),Q(tau)
    if tau<=0 or t<0:
        raise ValueError("positive time constant and forward time required")
    ex=exp_neg(t/tau)
    return tuple(sorted(Q(target)+(Q(init)-Q(target))*w for w in ex))


def euler(h,tau,n,init=X0,target=U):
    h,tau=Q(h),Q(tau)
    if h<=0 or tau<=0 or n<0:
        raise ValueError("positive step/constant and nonnegative count required")
    r=Q(1)-h/tau
    x=Q(init)
    data=[x]
    for _ in range(n):
        x=Q(target)+r*(x-Q(target))
        data.append(x)
    return tuple(data)


class Lab(unittest.TestCase):
    def test_equal_initial_target_different_time_constants(self):
        self.assertEqual(enclosure(0,1),(X0,X0))
        self.assertEqual(enclosure(0,2),(X0,X0))
        slow=enclosure(1,2)
        fast=enclosure(1,1)
        self.assertTrue(X0<slow[0]<slow[1]<fast[0]<fast[1]<U)
        self.assertEqual(enclosure(1,1),enclosure(2,2))
        self.assertTrue(Q(705,1000)<fast[0]<fast[1]<Q(706,1000))

    def test_time_unit_scale_invariant(self):
        self.assertEqual(enclosure(Q(5,2),Q(2)),enclosure(2500,2000))
        self.assertEqual(euler(Q(1,4),1,4),euler(250,1000,4))
        self.assertNotEqual(enclosure(2500,2000),enclosure(Q(5,2),2000))

    def test_euler_refinement_against_independent_exact_enclosure(self):
        a,b=enclosure(1,1)
        coarse=euler(Q(1,2),1,2)[-1]
        mid=euler(Q(1,4),1,4)[-1]
        fine=euler(Q(1,16),1,16)[-1]
        self.assertTrue(b<fine<mid<coarse)
        self.assertGreater(coarse-b,mid-a)
        self.assertGreater(mid-b,fine-a)

    def test_euler_sign_alternation_is_not_exact_overshoot(self):
        altern=euler(Q(3,2),1,4)
        blow=euler(3,1,3)
        self.assertEqual(altern,(Q(1,5),Q(7,5),Q(4,5),Q(11,10),Q(19,20)))
        self.assertEqual(blow,(Q(1,5),Q(13,5),Q(-11,5),Q(37,5)))
        self.assertEqual(euler(2,1,2),(Q(1,5),Q(9,5),Q(1,5)))
        self.assertLess(enclosure(3,1)[1],1)

    def test_switch_persists_state_changes_rate(self):
        pre=enclosure(1,1)
        low,high=pre
        new=Q(2,5)
        self.assertEqual(enclosure(0,1,low,new),(low,low))
        self.assertEqual(enclosure(0,1,high,new),(high,high))
        self.assertTrue(1-high>0>new-low)
        postlo=enclosure(1,1,low,new)[0]
        posthi=enclosure(1,1,high,new)[1]
        self.assertTrue(new<postlo<posthi<low)

    def test_equilibrium_and_reject_invalid_conditions(self):
        self.assertEqual(enclosure(3,2,U,U),(U,U))
        self.assertEqual(euler(3,1,3,U,U),(U,U,U,U))
        for t,tau in ((-1,1),(1,0),(1,-1)):
            with self.assertRaises(ValueError):
                enclosure(t,tau)


if __name__=="__main__":
    print("synthetic x(t=1) tau=1",tuple(float(v) for v in enclosure(1,1)),
          "tau=2",tuple(float(v) for v in enclosure(1,2)),
          "Euler h=3",euler(3,1,3),flush=True)
    unittest.main(verbosity=2)
