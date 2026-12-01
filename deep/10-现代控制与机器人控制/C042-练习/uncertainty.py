"""Deterministic, synthetic frequency-domain evidence; no hardware."""
import math
import sys
import unittest


def nominal(w):
    s = 1j*w
    return (s*s+1)/(1+s)**3


def plant(w, delta):
    s = 1j*w
    # Expanded numerator independently from nominal plus weight.
    return (s*s+delta*s+1+delta)/(1+s)**3


def absolute_weight(w):
    return 1/(1+1j*w)**2


def relative_required(error, reference):
    if reference == 0:
        return math.inf if error != 0 else None
    return abs(error/reference)


def lagged(w, tau):
    return nominal(w)/(1+1j*w*tau)


def relative_lag_weight(w, tau_max):
    return 1j*w*tau_max/(1+1j*w*tau_max)


def return_determinant(d1, d2, gain=.5):
    """I-gain*A*diag(d1,d2), A=[[1,1],[-1,-1]]."""
    return (1-gain*d1)*(1+gain*d2)+gain**2*d1*d2


class Witness(unittest.TestCase):
    def test_all_frequency_envelope_via_factorization(self):
        for w in (0, .01, .5, .99, 1, 1.01, 2, 20, 1e4):
            for d in (-1, -.6, 0, .8, 1):
                with self.subTest(w=w,d=d):
                    err = plant(w,d)-nominal(w)
                    self.assertLessEqual(abs(err-d*absolute_weight(w)), 1e-14)
                    self.assertLessEqual(abs(err), abs(absolute_weight(w))+1e-14)

    def test_exact_zero_and_small_denominator(self):
        self.assertEqual(nominal(1), 0)
        self.assertEqual(plant(1,1), -.5j)
        self.assertEqual(relative_required(plant(1,1), nominal(1)), math.inf)
        self.assertIsNone(relative_required(0,0))
        for n in (1, 10, 100, 1000):
            w = 1+1/(10*n)
            reference = 1j*w
            exact = abs(1+reference)/abs(1-w*w)
            self.assertAlmostEqual(
                relative_required(plant(w,1)-nominal(w), nominal(w)), exact)
        self.assertGreater(relative_required(
            plant(1.0001,1)-nominal(1.0001), nominal(1.0001)), 7000)

    def test_legitimate_lag_and_zero_continuation(self):
        for w in (0, .1, .999, 1, 1.001, 3, 100):
            for tau in (0, .01, .03, .06):
                normalized = -1j*w*tau/(1+1j*w*tau)
                bound = relative_lag_weight(w,.06)
                self.assertLessEqual(abs(normalized),abs(bound)+1e-15)
                self.assertAlmostEqual(lagged(w,tau), nominal(w)*(1+normalized))
        self.assertAlmostEqual(abs(relative_lag_weight(10,.06)), 0.6/math.sqrt(1.36))

    def test_structure_by_exact_trace(self):
        for d in (-1, 0, 1):
            self.assertEqual(return_determinant(d,d), 1)
        self.assertEqual(return_determinant(1,-1), 0)
        self.assertEqual(return_determinant(-1,1), 2)

    def test_mimo_output_side_order(self):
        # Explicit matrix entries for G=diag(1,0), Delta=[[0,1],[1,0]].
        g_delta = ((0,1),(0,0))
        delta_g = ((0,0),(1,0))
        e2 = (0,1)
        action = lambda mat,v: tuple(sum(a*b for a,b in zip(row,v)) for row in mat)
        self.assertEqual(action(g_delta,e2), (1,0))
        self.assertEqual(action(delta_g,e2), (0,0))
        self.assertNotEqual(g_delta, delta_g)


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        for w in (.5,.9,.99,.999,1,1.001,1.01,1.1,2):
            err = plant(w,1)-nominal(w)
            print(f"{w:.4f} abs={abs(err):.7f} rel="
                  f"{relative_required(err,nominal(w)):.7f}")
        print("repeated =", return_determinant(1,1),
              "independent =", return_determinant(1,-1))
    else:
        unittest.main()
