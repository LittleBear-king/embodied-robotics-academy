"""Fixed-wall scalar restitution, reset budgets, nonidentifiable duplicate impulses."""
from math import isfinite
import sys
import unittest

MASS=(2.,2.,.5)
J=(0.,1.,.5)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def momentum(v):
    return tuple(m*x for m,x in zip(MASS,v))


def energy(v):
    return dot(v,momentum(v))/2


def impact(v,e,j=J):
    if not isfinite(e) or not 0.<=e<=1. or not all(isfinite(x) for x in (*v,*j)):
        raise ValueError("requires finite state and restitution in [0,1]")
    g=sum(x*x/m for x,m in zip(j,MASS))
    if g<=0:
        raise ValueError("no effective normal impulse")
    u=dot(j,v)
    if u>=0:
        raise ValueError("no incoming normal velocity")
    p=-(1+e)*u/g
    vp=tuple(x+z*p/m for x,z,m in zip(v,j,MASS))
    return vp,p,(e*e-1)*u*u/(2*g)


def duplicated_impulse(p1,p2,j=J):
    return tuple(z*(p1+p2) for z in j)


class Evidence(unittest.TestCase):
    def test_independent_hand_linear_angular_and_energy_budget(self):
        vs=(0.,-2.,1.)
        vp,p,d=impact(vs,1/3)
        self.assertEqual(vp,(0.,-1.,3.))
        self.assertAlmostEqual(p,2.)
        self.assertEqual(momentum(vs),(0.,-4.,.5))
        self.assertEqual(momentum(vp),(0.,-2.,1.5))
        self.assertAlmostEqual(energy(vs),4.25)
        self.assertAlmostEqual(energy(vp),3.25)
        self.assertAlmostEqual(d,-1.)

    def test_full_norm_finite_difference_is_not_needed_energy_identity(self):
        j=(.3,.8,-.2)
        vm=(.6,-1.3,.4)
        for e in (0.,.1,.7,1.):
            vp,p,dk=impact(vm,e,j)
            self.assertAlmostEqual(dot(j,vp),-e*dot(j,vm))
            for before,after,z in zip(momentum(vm),momentum(vp),j):
                self.assertAlmostEqual(after-before,z*p)
            self.assertAlmostEqual(energy(vp)-energy(vm),dk)
            self.assertAlmostEqual(dk,p*(dot(j,vm)+dot(j,vp))/2)
            self.assertLessEqual(dk,0.)

    def test_restitution_endpoints_and_negative_witness(self):
        vm=(0.,-2.,1.)
        self.assertAlmostEqual(dot(J,impact(vm,0.)[0]),0.)
        self.assertAlmostEqual(energy(impact(vm,1.)[0]),energy(vm))
        bad=(0.,1.,-3.)
        self.assertGreater(abs(dot(J,bad)+(1/3)*dot(J,vm)),.9)

    def test_same_velocity_reset_multiple_nonnegative_contact_splits(self):
        actual=tuple(z*2 for z in J)
        for p1,p2 in ((0.,2.),(.4,1.6),(1.,1.),(2.,0.)):
            self.assertTrue(p1>=0 and p2>=0)
            self.assertEqual(duplicated_impulse(p1,p2),actual)
        (_,p,_)=impact((0.,-2.,1.),1/3)
        self.assertAlmostEqual(p,2.)

    def test_reject_non_incoming_zero_normal_and_bad_restitution(self):
        for state,e,j in (((0,1,0),.3,J),((0,0,0),.3,J),
                          ((0,-2,1),1.2,J),((0,-2,1),.2,(0,0,0))):
            with self.assertRaises(ValueError):
                impact(state,e,j)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        vm=(0.,-2.,1.)
        vp,p,d=impact(vm,1/3)
        print("incoming momentum",momentum(vm),"outgoing",momentum(vp),
              "impulse",p,"kinetic difference",d,"velocity reset",vp)
        print("indistinguishable impulse splits",(0.,2.),(1.,1.),(2.,0.))
    else:
        unittest.main()
