from dataclasses import replace
from fractions import Fraction as Q
import unittest
from rating import Catalog, FIXTURE, Stage, audit, dynamic_load, static_load


class RatingTests(unittest.TestCase):
    def test_dynamic_catalog_branch_threshold(self):
        c=Catalog()
        self.assertEqual(dynamic_load(Q(300),Q(90),c),300)
        self.assertEqual(dynamic_load(Q(450),Q(225),c),Q("589.5"))
        self.assertEqual(static_load(Q(300),Q(45),c),300)
        self.assertEqual(static_load(Q(900),Q(750),c),915)

    def test_independent_block_damage_equivalence(self):
        r=audit(FIXTURE)
        c=Catalog()
        self.assertEqual(r["N_cycle"],1800)
        self.assertEqual(r["effective_rpm"],72)
        expected=1/(Q(2,3)/(10**6*(c.C_n/300)**3)+Q(1,3)/(10**6*(c.C_n/Q("589.5"))**3))
        self.assertEqual(r["L10_revolutions"],expected)
        self.assertEqual(r["L10_hours_for_repeated_schedule"],expected/(60*72))

    def test_hold_can_fail_static_without_changing_dynamic_cycles(self):
        full=audit(FIXTURE)
        short=audit(FIXTURE[:2])
        self.assertEqual(full["L10_revolutions"],short["L10_revolutions"])
        self.assertFalse(full["clears_teaching_static_screen"])
        self.assertTrue(short["clears_teaching_static_screen"])
        self.assertEqual(full["s0"],Q(1000,915))
        self.assertGreater(full["L10_hours_for_repeated_schedule"],short["L10_hours_for_repeated_schedule"])

    def test_sign_of_speed_not_negative_revolutions(self):
        forward=FIXTURE[0],replace(FIXTURE[1],rpm=60),FIXTURE[-1]
        self.assertEqual(audit(forward),audit(FIXTURE))

    def test_only_hold_and_oscillation_refusal(self):
        self.assertEqual(audit(FIXTURE[-1:])["dynamic_status"],"no_revolution_based_life")
        o=Stage("small swing","oscillatory",1,10,100,0)
        r=audit(FIXTURE+(o,))
        self.assertEqual(r["dynamic_status"],"outside_simple_revolving_scope")
        self.assertNotIn("L10_revolutions",r)
        self.assertEqual(r["static_peak_n"],915)

    def test_malformed_domains(self):
        for bad in (replace(FIXTURE[0],minutes=0),replace(FIXTURE[-1],rpm=1),
                    replace(FIXTURE[0],rpm=0), replace(FIXTURE[0],radial_n=-1)):
            with self.assertRaises(ValueError):
                audit((bad,))
