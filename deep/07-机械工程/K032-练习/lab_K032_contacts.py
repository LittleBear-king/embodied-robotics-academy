"""Two fixed unilateral contact directions: a paper equilibrium witness, not bearing data."""
from fractions import Fraction as F
import unittest

C, S = F(4,5), F(3,5)
HALF = F(3,100)   # two paper force lines at axial x= +/- 30 mm


def exact(x):
    if isinstance(x,F) or type(x) is int:
        return F(x)
    raise ValueError("integer or Fraction; paper SI units")


def contacts(radial, axial):
    r,a=map(exact,(radial,axial))
    if r<0:
        raise ValueError("reversed radial direction not represented by fixed witness")
    n1=(r/C+a/S)/2
    n2=(r/C-a/S)/2
    necessary_moment=HALF*C*(n1-n2) # external +z moment for these lines
    return n1,n2,necessary_moment


def residual(radial,axial,moment,n1,n2):
    r,a,m,p,q=map(exact,(radial,axial,moment,n1,n2))
    return C*(p+q)-r,S*(p-q)-a, -HALF*C*p+HALF*C*q+m


def case_gate(radial,axial,moment):
    n1,n2,needed=contacts(radial,axial)
    if min(n1,n2)<0:
        return "TENSION_REQUIRED_NOT_REPRESENTED"
    if exact(moment)!=needed:
        return "MOMENT_INCOMPATIBLE_WITH_FIXED_WITNESS"
    if min(n1,n2)==0:
        return "AT_ZERO_CONTACT_BOUNDARY"
    return "PAPER_EQUILIBRIUM_ONLY"


class Checks(unittest.TestCase):
    def test_components_and_moment(self):
        n1,n2,m=contacts(96,24)
        self.assertEqual((n1,n2,m),(80,40,F(24,25)))
        self.assertEqual(residual(96,24,m,n1,n2),(0,0,0))
        self.assertEqual(case_gate(96,24,m),"PAPER_EQUILIBRIUM_ONLY")

    def test_balanced_and_reversed_axial(self):
        self.assertEqual(contacts(96,0),(60,60,0))
        self.assertEqual(contacts(96,-24),(40,80,F(-24,25)))

    def test_radial_axial_closure_not_arbitrary_moment_capacity(self):
        n1,n2,m=contacts(96,24)
        self.assertEqual(residual(96,24,0,n1,n2),(0,0,F(-24,25)))
        self.assertEqual(case_gate(96,24,0),"MOMENT_INCOMPATIBLE_WITH_FIXED_WITNESS")

    def test_contact_cone_and_zero_boundary(self):
        self.assertEqual(contacts(96,72)[:2],(120,0))
        self.assertEqual(case_gate(96,72,F(72,25)),"AT_ZERO_CONTACT_BOUNDARY")
        self.assertEqual(contacts(48,48)[:2],(70,-10))
        self.assertEqual(case_gate(48,48,F(48,25)),"TENSION_REQUIRED_NOT_REPRESENTED")

    def test_pure_axial_not_claimed_for_fixed_geometry(self):
        self.assertEqual(contacts(0,12)[:2],(10,-10))
        self.assertEqual(case_gate(0,12,F(12,25)),"TENSION_REQUIRED_NOT_REPRESENTED")

    def test_invalid_inputs(self):
        for args in ((-1,0),(True,0),(0,float("nan"))):
            with self.assertRaises(ValueError):
                contacts(*args)


if __name__=="__main__":
    for r,a,m in ((96,24,F(24,25)),(96,24,0),(96,72,F(72,25)),(48,48,F(48,25))):
        p,q,_=contacts(r,a)
        print("PAPER",r,a,m,"N,N,Nm -> normals",p,q,"residual",residual(r,a,m,p,q),case_gate(r,a,m))
    unittest.main(verbosity=2)
