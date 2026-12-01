"""Two-mode synthetic oscillator, outputs only; no external dependency."""
from math import inf, sqrt
import sys
import unittest

LOW = (2., .8, 1., 1.)
HIGH = (10., .2, 1., -.5)


def denominator(w, mode):
    wn, damp, _, _ = mode
    return complex(wn**2-w**2, damp*w)


def plant(w, full=True):
    return sum(b*c/denominator(w, mode)
               for mode in ((LOW, HIGH) if full else (LOW,))
               for _, _, b, c in (mode,))


def mean_energy(w, mode):
    wn, _, b, _ = mode
    q = b/denominator(w, mode)
    return (wn**2+w**2)*abs(q)**2/4


def coefficients(k):
    return 1., 104.16+.5*k, 80.8-.2*k, 400+98*k


def routh(k):
    a, b, c, d = coefficients(k)
    lead = (a*b-c)/a
    return 1., a, lead, c-a*d/lead, d


def limit(full=True):
    if not full:
        return inf, None
    # Im(P(jw))=0 -> -0.8 |D2|² + 0.1 |D1|² = 0.
    def imaginary_numerator(w):
        return -.8*abs(denominator(w, HIGH))**2 + .1*abs(denominator(w, LOW))**2

    lo, hi = 7., 9.
    assert imaginary_numerator(lo) < 0 < imaginary_numerator(hi)
    for _ in range(60):
        m = (lo+hi)/2
        if imaginary_numerator(m) < 0:
            lo = m
        else:
            hi = m
    w = (lo+hi)/2
    return -1/plant(w).real, w


class Tests(unittest.TestCase):
    def test_energy_near_residual_resonance(self):
        self.assertAlmostEqual(mean_energy(10, HIGH), 12.5)
        self.assertAlmostEqual(mean_energy(10, LOW), 26/(96**2+8**2))
        self.assertGreater(mean_energy(10, HIGH)/mean_energy(10, LOW), 4000)
        self.assertAlmostEqual(plant(0)-plant(0, False), -.005)

    def test_routh_and_frequency_oracles(self):
        k, w = limit()
        want = 2*371872/(11528+sqrt(11528**2+4*35*371872))
        self.assertAlmostEqual(k, want)
        self.assertAlmostEqual(w**2, coefficients(k)[2])
        self.assertAlmostEqual(abs(1+k*plant(w)), 0)
        self.assertTrue(all(x > 0 for x in routh(k-.1)))
        self.assertLess(routh(k+.1)[3], 0)

    def test_other_real_axis_intersection_is_positive(self):
        # This root is bracketed separately and cannot destabilize K > 0.
        lo, hi = 10., 14.
        self.assertGreater(plant(lo).imag, 0)
        self.assertLess(plant(hi).imag, 0)
        for _ in range(48):
            m = (lo+hi)/2
            if plant(m).imag > 0:
                lo = m
            else:
                hi = m
        self.assertGreater(plant((lo+hi)/2).real, 0)

    def test_gain_forty_full_not_reduced(self):
        self.assertLess(routh(40)[3], 0)
        self.assertGreater(4+40, 0)   # second order Hurwitz coefficients
        self.assertTrue(all(plant(w, False).imag < 0 for w in (.1, 2, 10, 100)))
        self.assertEqual(limit(False)[0], inf)

    def test_determinant_not_modal_denominator_sum(self):
        k = 17.
        for w in (2., 10., 12.):
            a, b, c, d = coefficients(k)
            s = 1j*w
            lhs = (((s+a)*s+b)*s+c)*s+d
            rhs = denominator(w, LOW)*denominator(w, HIGH)*(1+k*plant(w))
            self.assertAlmostEqual(abs(lhs-rhs), 0)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        k, w = limit()
        print(f"critical gain={k:.6f}, omega={w:.6f}; reduced limit=inf")
        print("open-loop energies at omega=10:", mean_energy(10, LOW), mean_energy(10, HIGH))
        print("Routh first-column at gain=40:", routh(40))
    else:
        unittest.main()
