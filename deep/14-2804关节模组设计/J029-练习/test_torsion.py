from math import degrees, radians
import unittest
from fractions import Fraction as Q
from torsion import SCAN, identify, linear_fit, normalized_mode, torque


class ScanTests(unittest.TestCase):
    def test_exact_fit_separate_branches_and_gap(self):
        out = identify(SCAN)
        self.assertEqual(out["gap_rad"],Q(".012"))
        self.assertEqual(out["datum_rad"],Q(".003"))
        self.assertEqual(out["negative"].stiffness_nm_per_rad,60)
        self.assertEqual(out["positive"].stiffness_nm_per_rad,80)

    def test_zero_cannot_identify_gap_and_missing_branch(self):
        changed = [(t,q) for t,q in SCAN if t] + [(0,Q(".008"))]
        self.assertEqual(identify(changed),identify(SCAN))
        with self.assertRaises(ValueError):
            identify([(t,q) for t,q in SCAN if t>=0])
        with self.assertRaises(ValueError):
            linear_fit([(2,0),(2,1)])

    def test_forward_constitutive_law(self):
        for t,q in SCAN:
            self.assertEqual(torque(q,"-.003",".009",60,80),t)
        self.assertEqual(torque(".009","-.003",".009",60,80),0)

    def test_datum_shift_and_sign_flip(self):
        base = identify(SCAN)
        shifted = identify([(t,q+100) for t,q in SCAN])
        inverted = identify([(-t,-q) for t,q in SCAN])
        self.assertEqual(shifted["gap_rad"],base["gap_rad"])
        self.assertEqual(shifted["datum_rad"],base["datum_rad"]+100)
        self.assertEqual(inverted["gap_rad"],base["gap_rad"])
        self.assertEqual(inverted["positive"].stiffness_nm_per_rad,60)
        with self.assertRaises(ValueError):
            identify([(t,-q) for t,q in SCAN])

    def test_engaged_mode_by_coupled_equations(self):
        jm,w2,hz = normalized_mode(80,".002",4,".040")
        self.assertEqual(jm,Q(".032"))
        self.assertEqual(w2,4500)
        jl = Q(".040")
        # mass-centered relative eigenmode shape (jl,-jm)
        self.assertEqual(80*(jl-(-jm))-w2*jm*jl,0)
        self.assertEqual(80*(-jm-jl)-w2*jl*(-jm),0)
        self.assertAlmostEqual(hz,10.676438,places=5)
        with self.assertRaises(ValueError):
            normalized_mode(0,".002",4,".040")

    def test_degrees_must_be_converted_for_rad_stiffness(self):
        sheet = [(t,degrees(float(q))) for t,q in SCAN]
        wrong_units = identify(sheet)["positive"].stiffness_nm_per_rad
        fixed = identify([(t,radians(q_deg)) for t,q_deg in sheet])
        self.assertAlmostEqual(float(wrong_units),1.3962634,places=6)
        self.assertAlmostEqual(float(fixed["positive"].stiffness_nm_per_rad),80)
        self.assertAlmostEqual(float(fixed["gap_rad"]),.012)

    def test_noisy_scan_slope_and_unequal_deflection(self):
        jitter = identify([(t,q+Q(".00001")*(-1 if i%2 else 1)) for i,(t,q) in enumerate(SCAN)])
        self.assertAlmostEqual(float(jitter["gap_rad"]),.012,places=3)
        neg = next(q for t,q in SCAN if t==-1)
        pos = next(q for t,q in SCAN if t==1)
        self.assertEqual(pos-neg,Q(".012")+Q(1,60)+Q(1,80))
