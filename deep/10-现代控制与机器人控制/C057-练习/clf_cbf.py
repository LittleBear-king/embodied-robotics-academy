"""Exact one-dimensional CLF-CBF QP witness, synthetic only."""
from fractions import Fraction as F
import sys
import unittest


def qp(x,ref,rho,lo,hi,dist):
    if x<0 or rho<=0 or lo>hi or dist<0:
        return "ASSUMPTION_INVALID",None
    left=max(lo,dist-x)
    if left>hi:
        return "HARD_CONSTRAINT_EMPTY",None
    a=x+1
    b=a*a/2
    u0=ref if a*ref+b<=0 else (ref-rho*a*b)/(1+rho*a*a)
    u=min(hi,max(left,u0))
    return "CANDIDATE",(u,max(F(0),a*u+b))


def surrogate(s,clearance_offset):
    return s,s-clearance_offset


def cost(u,delta,ref,rho):
    return ((u-ref)**2+rho*delta**2)/2


class Evidence(unittest.TestCase):
    def test_boundary_conflict_nonzero_slack(self):
        stat,(u,d)=qp(F(0),F(-2,5),F(4),F(-2,5),F(2,5),F(1,5))
        self.assertEqual(stat,"CANDIDATE")
        self.assertEqual((u,d),(F(1,5),F(7,10)))
        self.assertEqual(u-F(1,5),0)
        self.assertGreater(u,-F(1,2))  # zero-slack CLF would need u<=-.5

    def test_interior_kkt_and_direct_objective(self):
        state,(u,d)=qp(F(2),F(0),F(1),F(-2),F(2),F(1,5))
        self.assertEqual(state,"CANDIDATE")
        self.assertEqual((u,d),(F(-27,20),F(9,20)))
        self.assertEqual(u+3*d,0)  # free derivative after eliminating delta
        for i in range(-90,101):
            v=F(i,50)
            delta=max(0,3*v+F(9,2))
            self.assertLessEqual(cost(u,d,0,1),cost(v,delta,0,1))

    def test_hard_cbf_failure_not_fixed_by_any_clf_slack(self):
        stat=qp(F(0),F(0),F(100),F(-2,5),F(2,5),F(1,2))
        self.assertEqual(stat,("HARD_CONSTRAINT_EMPTY",None))
        self.assertLess(F(2,5)-F(1,2),0)
        self.assertEqual(qp(F(-1),F(0),F(1),F(-1),F(1),F(0)),
                         ("ASSUMPTION_INVALID",None))

    def test_surrogate_and_holding_are_not_safety_proofs(self):
        self.assertEqual(surrogate(F(3,10),F(2,5)),(F(3,10),F(-1,10)))
        x=F(1,10)
        _,(u,_)=qp(x,-x,F(1),F(-1),F(1),F(0))
        self.assertGreaterEqual(x+u,0)
        self.assertLess(x+2*u,0)

    def test_clf_not_relaxed_when_reference_within_zero_slack(self):
        st,res=qp(F(3),F(-2),F(2),F(-3),F(3),F(1,5))
        self.assertEqual((st,res),("CANDIDATE",(F(-2),F(0))))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        print(qp(F(0),F(-2,5),F(4),F(-2,5),F(2,5),F(1,5)))
        print(qp(F(2),F(0),F(1),F(-2),F(2),F(1,5)))
        print(qp(F(0),F(0),F(100),F(-2,5),F(2,5),F(1,2)))
    else:
        unittest.main()
