#!/usr/bin/env python3
"""Synthetic elastic circular shaft example. Exact coefficients with pi factored out."""
from fractions import Fraction as F
from math import isclose, pi
import unittest

G, LENGTH, TORQUE = 25_000, 60, 240


def section(ro, ri=0):
    """Return coefficients of area/pi and J/pi in mm² and mm⁴."""
    if not 0 <= ri < ro:
        raise ValueError("require positive outer radius and a smaller nonnegative inner radius")
    ro, ri = F(ro), F(ri)
    return ro**2-ri**2, (ro**4-ri**4)/2


def response(ro, ri, torque=TORQUE, length=LENGTH, shear_modulus=G):
    """Outer shear in MPa, angle in radians and energy in N·mm; each times pi."""
    if length <= 0 or shear_modulus <= 0:
        raise ValueError("length and modulus must be positive")
    _, j = section(ro,ri)
    stress = torque * ro / j
    twist = torque * length / (shear_modulus*j)
    return stress, twist, torque*twist/2


def section_midpoints(ro, ri, strips):
    ro, ri = F(ro), F(ri)
    dr = (ro-ri)/strips
    return sum(2*(ri+(i+F(1,2))*dr)**3*dr for i in range(strips))


def thin(ro,ri):
    """Return thin-wall J/pi, plus nominal wall shear times pi."""
    section(ro,ri)
    if ri == 0:
        raise ValueError("thin-wall comparison requires a tube")
    rm = F(ro+ri,2)
    t = ro-ri
    return 2*rm**3*t, TORQUE/(2*rm**2*t)


class TorsionChecks(unittest.TestCase):
    def test_equal_area_costs_envelope(self):
        a0,j0=section(3)
        a1,j1=section(5,4)
        self.assertEqual(a0,a1)
        self.assertEqual(j1/j0,F(41,9))
        t0,p0,u0=response(3,0)
        t1,p1,u1=response(5,4)
        self.assertEqual((t1/t0,p1/p0,u1/u0),(F(15,41),F(9,41),F(9,41)))

    def test_same_outer_radius_is_a_different_question(self):
        a0,j0=section(3)
        a1,j1=section(3,2)
        self.assertEqual((a1/a0,j1/j0),(F(5,9),F(65,81)))
        t0,p0,_=response(3,0)
        t1,p1,_=response(3,2)
        self.assertEqual((t1/t0,p1/p0),(F(81,65),F(81,65)))

    def test_exact_and_thin_wall_are_separate_checks(self):
        for ro,ri in ((5,4),(11,9),(3,1)):
            rm,t = F(ro+ri,2), ro-ri
            s = t/rm
            _,j=section(ro,ri)
            jthin,tau_thin=thin(ro,ri)
            tau_exact,*_=response(ro,ri)
            self.assertEqual(j/jthin,1+s*s/4)
            self.assertEqual(tau_exact/tau_thin,(1+s/2)/(1+s*s/4))
        j=section(5,4)[1]
        self.assertEqual((j-thin(5,4)[0])/j,F(1,82))

    def test_independent_annular_strips(self):
        for ro,ri in ((3,0),(5,4)):
            exact=section(ro,ri)[1]
            low=section_midpoints(ro,ri,4)
            mid=section_midpoints(ro,ri,8)
            high=section_midpoints(ro,ri,16)
            self.assertTrue(0 < low < mid < high < exact)
            self.assertEqual((exact-low)/(exact-mid),4)
            self.assertEqual((exact-mid)/(exact-high),4)

    def test_sign_energy_and_units(self):
        stress,angle,u=response(3,0)
        self.assertEqual(response(3,0,torque=-TORQUE),(-stress,-angle,u))
        self.assertEqual(u,TORQUE*angle/2)
        j_si=float(section(3)[1])*pi*1e-12
        theta_si=0.24*0.06/(25e9*j_si)
        self.assertTrue(isclose(theta_si,float(angle)/pi))

    def test_invalid_geometry_is_not_a_zero_result(self):
        for ro,ri in ((0,0),(3,3),(3,4),(3,-1)):
            with self.assertRaises(ValueError):
                section(ro,ri)
        with self.assertRaises(ValueError):
            thin(3,0)
        with self.assertRaises(ValueError):
            response(3,0,length=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
