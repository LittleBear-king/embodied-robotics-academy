"""Synthetic force, mode, root and power audit, separate from task solution."""
from dataclasses import dataclass, replace
from math import isfinite
import sys
import unittest

X=(-.2,.2)
H=.4
TOL=1e-9


@dataclass(frozen=True)
class Model:
    normal:float=50.
    eligible:tuple=(0,1)
    mu:float=.5
    capacity:float=40.
    drive:float=12.
    speed:float=.8
    draw:float=6.
    regen:float=4.
    epoch:int=7


@dataclass(frozen=True)
class Candidate:
    tangent:float
    forces:tuple
    epoch:int


def synth(t,m=Model()):
    # x_com=0, target moment=0, pressure center = -H*T/N.
    ln=m.normal/2+H*t/.4
    rn=m.normal-ln
    return Candidate(t,((t*ln/m.normal,ln),(t*rn/m.normal,rn)),m.epoch)


def nominal_control(primary,secondary,weight=1.,strict=True):
    if weight<=0 or not all(isfinite(x) for x in (primary,secondary,weight)):
        raise ValueError("finite goals and positive finite weight")
    unconstrained=primary if strict else (weight*primary+secondary)/(weight+1)
    return synth(max(-5.,min(7.5,unconstrained)))


def audit(c,m=Model()):
    verdict=[]
    if c.epoch!=m.epoch:
        return ("stale_epoch",)
    if (len(c.forces)!=len(X) or
        not all(isfinite(v) for v in (c.tangent,m.normal,m.mu,m.capacity,m.drive,
                                       m.speed,m.draw,m.regen,*(x for f in c.forces for x in f))) or
        min(m.normal,m.mu,m.capacity,m.drive,m.draw,m.regen)<0):
        return ("invalid_data",)
    if any(i not in m.eligible and (abs(fx)>TOL or abs(fn)>TOL)
           for i,(fx,fn) in enumerate(c.forces)):
        verdict.append("inactive_contact")
    if any(fn < -TOL or fn>m.capacity+TOL for _,fn in c.forces):
        verdict.append("normal")
    if any(abs(fx)>m.mu*fn+TOL for fx,fn in c.forces):
        verdict.append("friction")
    root_t=sum(fx for fx,fn in c.forces)-c.tangent
    root_n=sum(fn for fx,fn in c.forces)-m.normal
    root_m=sum(x*fn+H*fx for x,(fx,fn) in zip(X,c.forces))
    if max(map(abs,(root_t,root_n,root_m)))>TOL:
        verdict.append("root_wrench")
    if abs(c.tangent)>m.drive+TOL:
        verdict.append("drive")
    power=c.tangent*m.speed
    if power>m.draw+TOL:
        verdict.append("positive_power")
    if power< -m.regen-TOL:
        verdict.append("negative_power")
    return tuple(verdict)


class Evidence(unittest.TestCase):
    def test_soft_and_strict_keep_same_hard_contract(self):
        hard=nominal_control(10.,-5.,strict=True)
        soft=nominal_control(10.,-5.,strict=False)
        self.assertEqual((hard.tangent,soft.tangent),(7.5,2.5))
        self.assertEqual((audit(hard),audit(soft)),((),()))
        numbers=hard.forces
        for given,expected in zip(numbers,((4.875,32.5),(2.625,17.5))):
            self.assertAlmostEqual(given[0],expected[0])
            self.assertAlmostEqual(given[1],expected[1])

    def test_independent_signed_power_bounds(self):
        self.assertEqual(audit(synth(8.)),("positive_power",))
        self.assertEqual(audit(synth(-6.)),("negative_power",))
        self.assertEqual(audit(synth(-5.)),())
        self.assertEqual(audit(synth(8.),replace(Model(),speed=-.8,regen=7.)),())

    def test_failure_matrix_keeps_contact_friction_drive_separate(self):
        self.assertEqual(audit(synth(5.),replace(Model(),mu=.05)),("friction",))
        self.assertEqual(audit(synth(5.),replace(Model(),drive=4.)),("drive",))
        self.assertEqual(audit(synth(5.),replace(Model(),capacity=26.)),("normal",))
        self.assertEqual(audit(synth(0.),replace(Model(),eligible=(0,))),("inactive_contact",))
        self.assertEqual(audit(synth(0.),replace(Model(),epoch=8,eligible=())),("stale_epoch",))
        self.assertEqual(audit(Candidate(float("nan"),((0.,25.),(0.,25.)),7)),
                         ("invalid_data",))

    def test_false_good_total_force_but_root_moment_wrong(self):
        wrong=Candidate(5.,((2.5,25.),(2.5,25.)),7)
        self.assertAlmostEqual(sum(x*n+H*f for x,(f,n) in zip(X,wrong.forces)),2.)
        self.assertEqual(audit(wrong),("root_wrench",))

    def test_units_weight_change_and_checked_compatible_control(self):
        one=nominal_control(5.,-5.,weight=1.,strict=False)
        nine=nominal_control(5.,-5.,weight=9.,strict=False)
        self.assertEqual((one.tangent,nine.tangent),(0.,4.))
        self.assertEqual(nominal_control(5.,5.,strict=True),nominal_control(5.,5.,strict=False))
        with self.assertRaises(ValueError):
            nominal_control(5.,-5.,weight=-1.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for tag,c,m in (("strict",nominal_control(10.,-5.),Model()),
                        ("soft",nominal_control(10.,-5.,strict=False),Model()),
                        ("draw",synth(8.),Model()),("regen",synth(-6.),Model()),
                        ("friction",synth(5.),replace(Model(),mu=.05)),
                        ("root",Candidate(5.,((2.5,25.),(2.5,25.)),7),Model())):
            print(tag,c.tangent,c.forces,"power",c.tangent*m.speed,"audit",audit(c,m))
    else:
        unittest.main()
