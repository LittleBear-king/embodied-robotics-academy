#!/usr/bin/env python3
"""Synthetic exact and midpoint calculations; standard library, no external I/O."""
from fractions import Fraction as F
from itertools import product
import unittest


E, P = 3000, 3
GEOMETRIES = ((60,8,4), (60,4,8), (45,8,4))


def ei(b,h,modulus=E):
    if min(b,h,modulus) <= 0:
        raise ValueError("positive section and modulus required")
    return F(modulus*b*h**3,12)


def closed(L,rigidity,load=P):
    """Downward-positive slope (rad), downward deflection (mm), energy (N mm)."""
    if L <= 0 or rigidity <= 0:
        raise ValueError("positive span and rigidity required")
    rigidity = F(rigidity)
    return load*L**2/(2*rigidity), load*L**3/(3*rigidity), load**2*L**3/(6*rigidity)


def midpoint(L,rigidity,n,load=P):
    """Integrate curvature, weighted curvature, and energy separately."""
    if L <= 0 or rigidity <= 0 or n < 1:
        raise ValueError("positive span, rigidity and slice count required")
    dx = F(L,n)
    slope = displacement = energy = F(0)
    for i in range(n):
        x = (i+F(1,2))*dx
        arm = L-x
        moment = load*arm
        curvature = moment/rigidity
        slope += curvature*dx
        displacement += arm*curvature*dx
        energy += moment*curvature*dx/2
    return slope, displacement, energy


class CantileverChecks(unittest.TestCase):
    def test_three_exact_hand_results(self):
        rows = [closed(L,ei(b,h)) for L,b,h in GEOMETRIES]
        self.assertEqual(rows, [
            (F(27,640), F(27,16), F(81,32)),
            (F(27,2560), F(27,64), F(81,128)),
            (F(243,10240), F(729,1024), F(2187,2048)),
        ])

    def test_cubic_deflection_and_quadratic_rotation(self):
        base = closed(60,ei(8,4))
        double = closed(120,ei(8,4))
        self.assertEqual(tuple(z/x for x,z in zip(base,double)), (4,8,8))
        self.assertEqual(closed(45,ei(8,4))[1]/base[1], F(27,64))

    def test_midpoint_checks_independent_of_closed_expression(self):
        for L,b,h in GEOMETRIES:
            results = closed(L,ei(b,h))
            for n in (4,8,32):
                approximation = midpoint(L,ei(b,h),n)
                self.assertEqual(approximation[0],results[0])
                for i in (1,2):
                    self.assertEqual((results[i]-approximation[i])/results[i], F(1,4*n*n))

    def test_energy_work_and_inverse_loading(self):
        for L,b,h in GEOMETRIES:
            for load in (3,-3,0):
                theta, tip, u = closed(L,ei(b,h),load)
                self.assertEqual(u,load*tip/2)
                self.assertGreaterEqual(u,0)
                self.assertEqual((theta < 0,tip < 0),(load < 0,load < 0))

    def test_monotonic_interval_corners(self):
        endpoints = list(product((57,63),(8,),(F(38,10),F(42,10)),
                                 (2700,3300),(F(27,10),F(33,10))))
        candidates = [closed(L,ei(b,h,modulus),load)[1]
                      for L,b,h,modulus,load in endpoints]
        nominal = closed(60,ei(8,4))[1]
        self.assertEqual(min(candidates)/nominal,F(6859,11319))
        self.assertEqual(max(candidates)/nominal,F(11319,6859))
        self.assertLess(min(candidates),nominal)
        self.assertGreater(max(candidates),nominal)

    def test_si_and_geometry_error(self):
        mm = closed(60,ei(8,4))
        si = closed(F(60,1000),ei(8,4)*F(1,10**6))
        self.assertEqual(si,(mm[0],mm[1]/1000,mm[2]/1000))
        with self.assertRaises(ValueError):
            ei(0,4)
        with self.assertRaises(ValueError):
            closed(0,ei(8,4))


if __name__ == "__main__":
    unittest.main(verbosity=2)
