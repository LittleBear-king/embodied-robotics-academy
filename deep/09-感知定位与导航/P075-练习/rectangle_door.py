"""Synthetic continuous straight-sweep geometry, not an actual navigation check."""
from dataclasses import dataclass
from math import cos, hypot, isclose, isfinite, radians, sin
import sys
import unittest

A, B = 2.0, 0.5  # rectangular half length and half width
DOOR_HALF = 1.0


@dataclass(frozen=True)
class Case:
    name: str
    angle: float
    lateral: float = 0.0


CASES = (Case("long-axis-through", 0), Case("side-on", 90), Case("angled", 30),
         Case("touch-at-edge", 0, 0.5), Case("offset-but-inside", 0, 0.25))


def projected_half_width(angle):
    if not isfinite(angle):
        raise ValueError("finite angle required")
    theta = radians(angle)
    return A*abs(sin(theta))+B*abs(cos(theta))


def clears(half, lateral):
    if not isfinite(half) or not isfinite(lateral) or half < 0:
        raise ValueError("finite configuration required")
    envelope = half+abs(lateral)
    return envelope < DOOR_HALF and not isclose(envelope, DOOR_HALF, rel_tol=0, abs_tol=1e-12)


def evaluations(c):
    return {
        "rectangle_truth_in_toy": clears(projected_half_width(c.angle), c.lateral),
        "center_only": clears(0, c.lateral),
        "inner_circle": clears(min(A, B), c.lateral),
        "outer_circle": clears(hypot(A, B), c.lateral),
    }


def errors():
    false_admit = {k: [] for k in ("center_only", "inner_circle", "outer_circle")}
    false_refuse = {k: [] for k in false_admit}
    for c in CASES:
        result = evaluations(c)
        truth = result["rectangle_truth_in_toy"]
        for name in false_admit:
            if result[name] and not truth:
                false_admit[name].append(c.name)
            elif truth and not result[name]:
                false_refuse[name].append(c.name)
    return false_admit, false_refuse


class Test(unittest.TestCase):
    def test_independent_projection_and_sign_symmetry(self):
        self.assertAlmostEqual(projected_half_width(0), 0.5)
        self.assertAlmostEqual(projected_half_width(90), 2)
        self.assertAlmostEqual(projected_half_width(30), 1+(3**0.5)/4)
        self.assertEqual(projected_half_width(-30), projected_half_width(30))

    def test_known_rectangle_and_contact_answers(self):
        self.assertEqual([evaluations(c)["rectangle_truth_in_toy"] for c in CASES],
                         [True, False, False, False, True])
        self.assertFalse(clears(0.5, 0.5))
        self.assertTrue(clears(0.5, 0.49))

    def test_two_error_types_distinct_by_named_case(self):
        admit, refuse = errors()
        self.assertEqual(admit, {"center_only": ["side-on", "angled", "touch-at-edge"],
                                 "inner_circle": ["side-on", "angled"], "outer_circle": []})
        self.assertEqual(refuse, {"center_only": [], "inner_circle": [],
                                  "outer_circle": ["long-axis-through", "offset-but-inside"]})

    def test_sizes_and_invalid_input(self):
        self.assertGreater(hypot(A, B), projected_half_width(0))
        with self.assertRaises(ValueError):
            clears(0.5, float("nan"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for c in CASES:
            print(c.name, projected_half_width(c.angle), evaluations(c))
        print("false-allow / false-reject:", errors())
