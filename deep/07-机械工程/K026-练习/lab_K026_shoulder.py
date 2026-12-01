#!/usr/bin/env python3
"""Synthetic nominal and elastic local screening; no physical design signoff."""
from dataclasses import dataclass, replace
from math import hypot, isclose, isfinite, pi, sqrt
import unittest


@dataclass(frozen=True)
class Cut:
    name: str
    diameter: float
    axial: float
    bending: float
    torsion: float
    k_axial: float = 1
    k_bending: float = 1
    k_torsion: float = 1


A=Cut("plain",8,100,800,240)
B=Cut("shoulder",6,100,240,240,1.2,1.8,1.4)


def components(cut, side=1, local=False):
    d=cut.diameter
    loads=(cut.axial,cut.bending,cut.torsion)
    factors=(cut.k_axial,cut.k_bending,cut.k_torsion)
    if not isfinite(d) or d<=0 or not all(map(isfinite,loads)):
        raise ValueError("invalid geometry or loads")
    if side not in (-1,1):
        raise ValueError("side must identify an opposing fiber")
    if local and any(k is None or not isfinite(k) or k<1 for k in factors):
        raise ValueError("missing or invalid teaching concentration factors")
    ka,kb,kt=factors if local else (1,1,1)
    sa=ka*4*cut.axial/(pi*d*d)
    sb=kb*side*32*cut.bending/(pi*d**3)
    tt=kt*16*cut.torsion/(pi*d**3)
    return sa,sb,tt


def vm(sigma,tau):
    return hypot(sigma,sqrt(3)*tau)


def principals(sigma,tau):
    radius=hypot(sigma/2,tau)
    return (sigma/2+radius,0,sigma/2-radius)


def worst(cut,local=False):
    def demand(side):
        axial,bending,shear=components(cut,side,local)
        return vm(axial+bending,shear)
    return max(demand(-1),demand(1))


def classify(low,high,limit):
    if not all(map(isfinite,(low,high,limit))) or limit<=0 or not 0<=low<=high:
        raise ValueError("expected positive limit and ordered demand interval")
    if high<=limit:
        return "within-model"
    if low>limit:
        return "outside-model"
    return "undecided"


class ShoulderChecks(unittest.TestCase):
    def test_nominal_hand_coefficients(self):
        for cut,want in ((A,(6.25,50,7.5)),(B,(100/9,320/9,160/9))):
            row=components(cut)
            self.assertTrue(all(isclose(x*pi,y) for x,y in zip(row,want)))
        self.assertGreater(worst(A),worst(B))

    def test_concentration_changes_governing_cut(self):
        self.assertGreater(worst(B,True),worst(A,True))
        self.assertLess(worst(B,True),30)
        demand=worst(B,True)
        self.assertAlmostEqual(demand, hypot(40/3+64, sqrt(3)*224/9)/pi)
        self.assertFalse(isclose(demand,1.8*worst(B)))

    def test_tensor_invariant_and_tresca(self):
        for sigma,tau in ((20,0),(0,10),(21,-9),(-25,11)):
            a,b,c=principals(sigma,tau)
            independent=sqrt(((a-b)**2+(b-c)**2+(c-a)**2)/2)
            self.assertAlmostEqual(vm(sigma,tau),independent)
            self.assertGreaterEqual(a-c+1e-12,independent)
        self.assertAlmostEqual(vm(0,10),10*sqrt(3))
        self.assertAlmostEqual(principals(0,10)[0]-principals(0,10)[2],20)

    def test_bending_surface_changes_when_axial_load_reverses(self):
        pos=replace(B,axial=100)
        neg=replace(B,axial=-100)
        def f(c,side):
            a,b,t=components(c,side,True)
            return vm(a+b,t)
        self.assertGreater(f(pos,1),f(pos,-1))
        self.assertGreater(f(neg,-1),f(neg,1))
        self.assertAlmostEqual(worst(pos,True),worst(neg,True))

    def test_interval_contract_three_way_and_margin_boundary(self):
        factors=(replace(B,k_bending=1.6,k_torsion=1.2),replace(B,k_bending=2.2,k_torsion=1.6))
        low,high=[worst(c,True) for c in factors]
        self.assertEqual(classify(low,high,35),"within-model")
        self.assertEqual(classify(low,high,30),"undecided")
        self.assertEqual(classify(low,high,20),"outside-model")
        self.assertEqual(classify(low,high,high),"within-model")

    def test_incomplete_inputs_are_not_approval(self):
        for cut in (replace(B,diameter=0),replace(B,k_bending=None),replace(B,torsion=float("nan"))):
            with self.assertRaises(ValueError):
                worst(cut,True)
        self.assertAlmostEqual(worst(replace(B,k_bending=None)),worst(B))


if __name__=="__main__":
    unittest.main(verbosity=2)
