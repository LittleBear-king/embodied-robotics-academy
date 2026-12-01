"""One synthetic sensor-model change; no device, environment, or execution controls."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Fixed:
    a: Q = Q("9/10")
    x0: Q = Q(1)
    steps: int = 4
    gains: tuple[Q, ...] = (Q("1/4"), Q("1/2"))
    scales: tuple[int, ...] = (1, 4)
    upper_ratio: Q = Q("4/5")


PARAM = Fixed()


def next_state(x, a, k, scale, amplitude):
    y = scale*x
    if amplitude is not None:
        y = max(-amplitude, min(amplitude, y))
    return a*x-k*y


def trace(p, k, scale, amplitude):
    x, states = p.x0, []
    for _ in range(p.steps):
        x = next_state(x, p.a, k, scale, amplitude)
        states.append(x)
    return tuple(states)


def pair(p, amplitude):
    if amplitude is not None and amplitude <= 0:
        raise ValueError("nonpositive observation bound")
    out = {}
    for scale in p.scales:
        b, n = (sum(x*x for x in trace(p, k, scale, amplitude)) for k in p.gains)
        out[scale] = (b, n, n <= p.upper_ratio*b)
    return out


class Tests(unittest.TestCase):
    def test_linear_reference_independent_geometric_check(self):
        for g, (base, new, _) in pair(PARAM, None).items():
            self.assertEqual(
                (base, new),
                tuple(sum((PARAM.a-k*g)**(2*j) for j in range(1, 5)) for k in PARAM.gains),
            )

    def test_one_change_flips_only_shifted_finite_claim(self):
        original, altered = pair(PARAM, None), pair(PARAM, Q(1))
        self.assertEqual(original[1], altered[1])
        self.assertFalse(original[4][2])
        self.assertEqual(altered[4], (Q(214961509, 400000000), Q(5800309, 25000000), True))

    def test_switched_trace_witness(self):
        self.assertEqual(trace(PARAM, PARAM.gains[1], 4, Q(1)),
                         (Q("2/5"), Q("-7/50"), Q("77/500"), Q("-847/5000")))

    def test_two_cycle_refutes_global_convergence(self):
        k = PARAM.gains[1]
        x = k/(1+PARAM.a)
        self.assertGreater(4*x, 1)
        self.assertEqual(trace(replace(PARAM, x0=x), k, 4, Q(1)),
                         (-x, x, -x, x))

    def test_clip_threshold_continuity_and_odd_symmetry(self):
        for k in PARAM.gains:
            self.assertEqual(next_state(Q(1, 4), PARAM.a, k, 4, Q(1)),
                             next_state(Q(1, 4), PARAM.a, k, 4, None))
            for x in (Q("1/10"), Q("5/19"), Q(1)):
                self.assertEqual(next_state(-x, PARAM.a, k, 4, Q(1)),
                                 -next_state(x, PARAM.a, k, 4, Q(1)))
        with self.assertRaises(ValueError):
            pair(PARAM, Q(0))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for cap in (None, Q(1)):
            print(f"observation cap={cap}: {pair(PARAM, cap)}")
        print("counterexample cycle", trace(replace(PARAM, x0=Q(5, 19)),
                                                PARAM.gains[1], 4, Q(1)))
    else:
        unittest.main()
