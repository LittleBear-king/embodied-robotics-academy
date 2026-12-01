"""One offline Gauss–Newton step on incompatible synthetic observations."""
from math import isclose, isfinite
import sys
import unittest


def residual(x):
    return x*x - 4, x - 0.75


def analytic(x):
    return 2*x, 1.0


def central(x, h):
    if not isfinite(x) or not isfinite(h) or h <= 0 or x+h == x-h:
        raise ValueError("finite nonzero distinguishable perturbation required")
    return tuple((upper-lower)/(2*h) for upper, lower in zip(residual(x+h), residual(x-h)))


def energy(values):
    return sum(r*r for r in values)


def step(x, jac=analytic):
    if not isfinite(x):
        raise ValueError("finite starting value required")
    values, slopes = residual(x), jac(x)
    scale = sum(j*j for j in slopes)
    if not isfinite(scale) or scale <= 0:
        raise ValueError("invalid local curvature")
    d = -sum(j*r for j, r in zip(slopes, values))/scale
    if not isfinite(d):
        raise ValueError("invalid increment")
    predicted = tuple(r+j*d for r, j in zip(values, slopes))
    actual = residual(x+d)
    accepted = energy(actual) < energy(values)
    return x+d, d, predicted, actual, accepted


class Test(unittest.TestCase):
    def test_central_agrees_at_two_nontrivial_signs_and_zero(self):
        for x in (-1.5, 0.0, 1.0, 2.25):
            for a, n in zip(analytic(x), central(x, 1e-5)):
                self.assertTrue(isclose(a, n, abs_tol=1e-8))

    def test_manual_scalar_normal_equation(self):
        candidate, d, predicted, observed, use = step(1.0)
        self.assertAlmostEqual(d, 23/20)
        self.assertAlmostEqual(candidate, 43/20)
        self.assertAlmostEqual(2*predicted[0]+predicted[1], 0)
        self.assertAlmostEqual(observed[0], 249/400)
        self.assertTrue(use)

    def test_objective_decreases_despite_worsened_second_edge(self):
        _, _, predicted, observed, use = step(1.0)
        start = residual(1.0)
        self.assertGreater(abs(observed[1]), abs(start[1]))
        self.assertLess(energy(observed), energy(start))
        self.assertAlmostEqual(energy(predicted), 49/20)
        self.assertLess(energy(observed), energy(predicted))
        self.assertAlmostEqual(energy(observed), (249/400)**2+(7/5)**2)
        self.assertTrue(use)

    def test_wrong_direction_proposal_rejected_and_derivative_disagrees(self):
        wrong = lambda x: (-2*x, -1.0)
        self.assertNotAlmostEqual(wrong(1.0)[0], central(1.0, 1e-5)[0])
        _, d, _, actual, use = step(1.0, wrong)
        self.assertAlmostEqual(d, -23/20)
        self.assertGreater(energy(actual), energy(residual(1.0)))
        self.assertFalse(use)

    def test_degenerate_local_model_and_indistinguishable_step(self):
        with self.assertRaises(ValueError):
            step(1.0, lambda x: (0.0, 0.0))
        with self.assertRaises(ValueError):
            central(1.0, 1e-100)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, value in zip(("candidate", "increment", "linear residuals", "actual residuals", "cost decreased"), step(1.0)):
            print(name, value)
