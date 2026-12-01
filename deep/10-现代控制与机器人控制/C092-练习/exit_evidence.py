"""Synthetic optimization diagnostics; no external I/O or actions."""
from dataclasses import dataclass, replace
from decimal import Decimal as D
from math import isfinite
import sys
import unittest

H = (1., 4.)
G = (-2., -2.)
LO = (0., 0.)
HI = (1., 1.)


@dataclass(frozen=True)
class Candidate:
    key: tuple[str, int]
    iteration: int
    x: tuple[float, float]
    lower: tuple[float, float]
    upper: tuple[float, float]
    status: str


def evidence(c):
    if any(len(v) != len(H) for v in (c.x, c.lower, c.upper)):
        raise ValueError("wrong candidate shape")
    values = c.x+c.lower+c.upper
    if not all(isfinite(t) for t in values):
        raise ValueError("nonfinite candidate")
    primal = dual = sign = complement = 0.
    for x, a, b, h, g, low, high in zip(c.x, c.lower, c.upper, H, G, LO, HI):
        primal = max(primal, low-x, x-high)
        dual = max(dual, abs(h*x+g-a+b))
        sign = max(sign, -a, -b)
        complement = max(complement, abs(a*(x-low)), abs(b*(high-x)))
    return primal, dual, sign, complement


def solve(key, budget, tol=1e-8):
    if budget < 0 or not isfinite(tol) or tol < 0:
        raise ValueError("invalid budget or tolerance")
    x = (0., 0.)
    for k in range(budget+1):
        grad = tuple(h*t+g for h, t, g in zip(H, x, G))
        a = tuple(max(v, 0.) if t == l else 0. for t, l, v in zip(x, LO, grad))
        b = tuple(max(-v, 0.) if t == u else 0. for t, u, v in zip(x, HI, grad))
        candidate = Candidate(key, k, x, a, b, "iteration-limit")
        if max(evidence(candidate)) <= tol:
            return replace(candidate, status="residual-converged")
        if k < budget:
            x = tuple(max(l, min(u, t-v/8)) for t, v, l, u in zip(x, grad, LO, HI))
    return candidate


def review(candidate, expected_key, tol=1e-8):
    if candidate.key != expected_key:
        return "wrong-problem", None
    try:
        residuals = evidence(candidate)
    except ValueError:
        return "invalid-numeric", None
    if candidate.status != "residual-converged":
        return "unverified-exit", residuals
    return ("certified-for-toy" if max(residuals) <= tol else "residual-too-large"), residuals


def loss_on_parse():
    x, rhs = "10000000000000000", "10000000000000001"
    return abs(float(rhs)-float(x)), abs(D(rhs)-D(x))


class Tests(unittest.TestCase):
    def test_independent_component_optimum(self):
        c = solve(("epoch-A", 2), 64)
        self.assertEqual(review(c, c.key)[0], "certified-for-toy")
        self.assertAlmostEqual(c.x[0], 1.)
        self.assertAlmostEqual(c.x[1], .5)
        self.assertEqual(c.upper, (1., 0.))

    def test_feasible_iterate_not_optimum_at_limit(self):
        c = solve(("epoch-A", 2), 1)
        self.assertEqual(c.x, (.25, .25))
        self.assertEqual(review(c, c.key), ("unverified-exit", (0., 1.75, 0., 0.)))

    def test_wrong_problem_and_forged_success(self):
        c = solve(("epoch-A", 2), 64)
        self.assertEqual(review(c, ("epoch-A", 3)), ("wrong-problem", None))
        bad = replace(c, upper=(0., 0.))
        self.assertEqual(review(bad, bad.key)[0], "residual-too-large")

    def test_unrounded_source_is_separate_evidence(self):
        self.assertEqual(loss_on_parse(), (0., D("1")))

    def test_complementarity_and_nonfinite(self):
        c = Candidate(("epoch-A", 2), 0, (.5, .5), (0., 0.), (1.5, 0.),
                      "residual-converged")
        self.assertEqual(evidence(c), (0., 0., 0., .75))
        self.assertEqual(review(c, c.key)[0], "residual-too-large")
        bad = replace(c, x=(float("nan"), .5))
        self.assertEqual(review(bad, bad.key), ("invalid-numeric", None))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for n in (0, 1, 64):
            candidate = solve(("epoch-A", 2), n)
            print(f"{n=}, {candidate=}, {review(candidate, candidate.key)=}")
        print("rounded float vs decimal source:", loss_on_parse())
    else:
        unittest.main()
