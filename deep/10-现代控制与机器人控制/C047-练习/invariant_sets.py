"""Exact interval proof auxiliaries, synthetic only."""
from fractions import Fraction as F
from itertools import product
import sys
import unittest


def shift(a,b):
    return a[0]+b[0],a[1]+b[1]


def scale(interval,k):
    return tuple(sorted(k*x for x in interval))


def pre_tighten(outer,error):
    a,b=outer[0]-error[0],outer[1]-error[1]
    return None if a>b else (a,b)


def included(inner,outer):
    return outer[0]<=inner[0]<=inner[1]<=outer[1]


def step(interval,a,dist):
    return shift(scale(interval,a),dist)


def reachable(a,dist,n):
    r=(F(0),F(0))
    for _ in range(n):
        r=step(r,a,dist)
    return r


A=F(1,2)
W=(F(-1,10),F(1,10))
R=(F(-1,5), F(1,5))
X=(F(-1),F(1))
U=(F(-1,5),F(1,5))
K=F(-1,2)


class Evidence(unittest.TestCase):
    def test_closed_form_and_endpoint_enumeration(self):
        for n in range(8):
            bound=F(1,5)*(1-A**n)
            edge=[]
            for word in product(W,repeat=n):
                edge.append(sum((A**i * w for i,w in enumerate(word)),F(0)))
            self.assertEqual(reachable(A,W,n),(-bound,bound))
            self.assertEqual(reachable(A,W,n),(min(edge),max(edge)))

    def test_finite_reach_set_not_invariant_and_outer_is(self):
        self.assertEqual(step(R,A,W),R)
        for n in (0,1,2,5,16):
            seen=reachable(A,W,n)
            self.assertFalse(included(step(seen,A,W),seen))
            tail=F(1,5)*A**n
            self.assertEqual(shift(seen,(-tail,tail)),R)
        too_small=(F(-19,100),F(19,100))
        self.assertGreater(step(too_small,A,W)[1],too_small[1])

    def test_tightened_constraints_independent_boundary_quantifier(self):
        for orig,error,expect in (
            (X,R,(F(-4,5), F(4,5))),
            (U,scale(R,K),(F(-1,10), F(1,10))),
        ):
            self.assertEqual(pre_tighten(orig,error),expect)
            for nominal,dev in product(expect,error):
                self.assertTrue(orig[0]<=nominal+dev<=orig[1])
            self.assertGreater(expect[1]+F(1,10000)+error[1],orig[1])

    def test_empty_singleton_and_asymmetry(self):
        self.assertIsNone(pre_tighten((F(-2,25),F(2,25)),scale(R,K)))
        self.assertEqual(pre_tighten((F(-1,10),F(1,10)),scale(R,K)),(0,0))
        d=(F(-1,20),F(3,20))
        r=(F(-1,10),F(3,10))
        self.assertEqual(step(r,A,d),r)
        self.assertEqual(scale(r,K),(F(-3,20),F(1,20)))
        self.assertEqual(pre_tighten(U,scale(r,K)),(F(-1,20),F(3,20)))

    def test_mpc_tube_embedded_rollout_and_initial_condition(self):
        nominal,error=F(3,5),F(1,5)
        actual=nominal+error
        for w in W+W[::-1]+W:
            v=F(-1,10)
            u=v+K*(actual-nominal)
            self.assertTrue(U[0]<=u<=U[1])
            nominal+=v  # true plant A_plant=1, B=1
            actual+=u+w
            self.assertEqual(actual-nominal,A*error+w)
            error=actual-nominal
            self.assertTrue(R[0]<=error<=R[1])
            self.assertTrue(X[0]<=actual<=X[1])
        # Nominal state can fit while invalid initial error violates real constraint.
        self.assertGreater(F(4,5)+F(21,100),X[1])


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for n in range(6):
            print(n,reachable(A,W,n))
        print("invariant",R,"tight state",pre_tighten(X,R),
              "tight input",pre_tighten(U,scale(R,K)))
        print("empty",pre_tighten((F(-2,25),F(2,25)),scale(R,K)))
    else:
        unittest.main()
