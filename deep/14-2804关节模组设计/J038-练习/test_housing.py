from dataclasses import replace
from fractions import Fraction as Q
import unittest
from housing import A,B,solve_beam,solve_heat


class HousingTests(unittest.TestCase):
    def test_independent_thermal_node_balance(self):
        for c in (A,B):
            h=solve_heat(c)
            b0=(h["hot"]-h["after_bulk"])/h["bulk"]
            b1=(h["after_bulk"]-h["after_contact"])/c.contact_k_w
            b2=(h["after_contact"]-25)/c.sink_k_w
            bypass=(h["hot"]-25)/c.bypass_k_w
            self.assertEqual((b0-b1,b1-b2,b2+bypass-15),(0,0,0))

    def test_known_thermal_numbers_and_contact_only(self):
        self.assertEqual(solve_heat(A)["bulk"],Q(1,15))
        self.assertEqual(solve_heat(B)["bulk"],Q("2.5"))
        self.assertAlmostEqual(float(solve_heat(A)["rise"]),9.9272727)
        self.assertGreater(solve_heat(replace(A,contact_k_w=Q("1.2")))["rise"],solve_heat(A)["rise"])
        self.assertEqual(solve_heat(A,p=0)["hot"],25)

    def test_virtual_work_independent_quadrature(self):
        r=solve_beam(A)
        n=512
        dx=A.length_m/n
        integral=sum(30*(A.length_m-(i+Q(1,2))*dx)**2*dx
                     for i in range(n))/(A.e_pa*r["second_moment_m4"])
        self.assertAlmostEqual(float(integral/r["rigid_m"]),1.,places=5)
        self.assertEqual(r["nominal_pa"],14_062_500)

    def test_thickness_has_opposite_effects_in_the_two_models(self):
        c=replace(A,t_m=2*A.t_m)
        self.assertEqual(solve_heat(c)["bulk"],2*solve_heat(A)["bulk"])
        self.assertEqual(solve_beam(c)["rigid_m"],solve_beam(A)["rigid_m"]/8)
        self.assertEqual(solve_beam(c)["nominal_pa"],solve_beam(A)["nominal_pa"]/4)

    def test_compliance_and_local_factor_are_not_material_allowables(self):
        self.assertEqual(solve_beam(B)["rigid_m"],10*solve_beam(A)["rigid_m"])
        flexible=replace(A,k_rot_nm_per_rad=Q(1500))
        self.assertEqual(solve_beam(flexible)["base_rotation_m"],Q(".0000125"))
        self.assertEqual(solve_beam(A)["local_proxy_pa"],Q(253125000,8))

    def test_reject_incomplete_model_parameters(self):
        with self.assertRaises(ValueError):
            solve_heat(replace(A,heat_area_m2=0))
        with self.assertRaises(ValueError):
            solve_beam(replace(A,k_rot_nm_per_rad=0))
