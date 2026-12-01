"""Synthetic linear cantilever creep and separate free expansion."""
from math import isfinite, exp, expm1
import unittest

# temperature C: paper direction: (instantaneous MPa, creep gain, tau min, alpha /K)
PAPER = {
    25: {"flat": (2400, .15, 30, 45e-6), "oblique": (1700,.35,22,70e-6),
         "upright": (1000,.25,15,100e-6)},
    40: {"flat": (1800,.35,20,45e-6), "oblique": (1500,1.6,14,70e-6),
         "upright": (900,.20,9,100e-6)},
}
L, W, H = .070, .012, .006
I = W * H**3 / 12


def evidence(t, temperature, direction, force=1.):
    if (not all(isfinite(x) for x in (t, temperature, force))
        or not 0 <= t <= 120 or not 0 <= force <= 1 or temperature not in PAPER
        or direction not in PAPER[temperature]):
        raise ValueError("outside paper evidence")
    e, gain, tau, alpha = PAPER[temperature][direction]
    j = (1 - gain*expm1(-t/tau)) / (e * 1e6)
    return (j, 1e3 * force*L**3/(3*I)*j, 1e3*L*alpha*(temperature-25))


class Checks(unittest.TestCase):
    def test_instantaneous_SI(self):
        j, d, th = evidence(0,25,"flat")
        self.assertAlmostEqual(j, 1/2.4e9)
        self.assertAlmostEqual(d, .2205504115)
        self.assertEqual(th,0)

    def test_short_and_long_order_cross(self):
        self.assertLess(evidence(0,40,"oblique")[1],evidence(0,40,"upright")[1])
        self.assertGreater(evidence(120,40,"oblique")[1],evidence(120,40,"upright")[1])
        for temp in PAPER:
            for d in PAPER[temp]:
                a,b,c=[evidence(t,temp,d)[1] for t in (0,30,120)]
                self.assertTrue(0 < a < b < c)

    def test_one_relaxation_time_and_compliance_bound(self):
        e, gain, tau, _ = PAPER[40]["oblique"]
        j = evidence(tau,40,"oblique")[0]
        self.assertAlmostEqual(j*e*1e6, 1+gain*(1-exp(-1)))
        self.assertGreater((1+gain)/(e*1e6),evidence(120,40,"oblique")[0])

    def test_free_expansion_distinct_from_bending(self):
        self.assertAlmostEqual(evidence(30,40,"flat",0)[2],.04725)
        self.assertEqual(evidence(30,40,"flat",0)[1],0.)
        self.assertAlmostEqual(evidence(30,40,"flat",0.5)[1]*2,evidence(30,40,"flat")[1])

    def test_unsupported_axes_time_and_temperature_rejected(self):
        for t,temp,d,f in ((-1,25,"flat",1), (121,25,"flat",1),(30,39,"flat",1),
                          (30,40,"X",1),(30,40,"flat",2),(float("nan"),40,"flat",1)):
            with self.assertRaises(ValueError):
                evidence(t,temp,d,f)


if __name__ == "__main__":
    for temp, directions in PAPER.items():
        for d in directions:
            print(temp,d,"mm bend t=0/30/120:", *[f"{evidence(t,temp,d)[1]:.5f}" for t in (0,30,120)],
                  "mm free axial:", f"{evidence(0,temp,d)[2]:.5f}")
    unittest.main(verbosity=2)
