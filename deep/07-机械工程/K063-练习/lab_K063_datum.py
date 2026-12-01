"""Paper two-hole coordinates; not a tolerance standard or inspection procedure."""
from fractions import Fraction as F
import unittest

TARGET = ((0, 0), (5, 0))


def squared_errors(target, observed, origin, u, v):
    if len(target) != len(observed) or len(target) != 2:
        raise ValueError("requires two ordered fictional holes")
    dot = lambda a, b: sum(F(x)*y for x, y in zip(a, b))
    if dot(u, u) != 1 or dot(v, v) != 1 or dot(u, v) != 0:
        raise ValueError("require orthonormal paper datum")
    if u[0]*v[1]-u[1]*v[0] != 1:
        raise ValueError("require agreed positive hand")
    out = []
    for point, wanted in zip(observed, target):
        d = (point[0]-origin[0], point[1]-origin[1])
        p = (dot(d, u), dot(d, v))
        out.append(sum((x-y)**2 for x, y in zip(p, wanted)))
    return tuple(out)


class Tests(unittest.TestCase):
    def test_translation_is_not_position_error(self):
        obs = ((10, 20), (15, 20))
        self.assertEqual(squared_errors(TARGET, obs, (10, 20), (1, 0), (0, 1)), (0, 0))
        self.assertEqual(squared_errors(TARGET, obs, (0, 0), (1, 0), (0, 1)), (500, 500))

    def test_rigid_rotated_coordinate_frame(self):
        obs = ((10, 20), (10, 25))
        self.assertEqual(squared_errors(TARGET, obs, (10, 20), (0, 1), (-1, 0)), (0, 0))

    def test_correct_span_but_position_error(self):
        obs = ((11, 20), (16, 20))
        self.assertEqual(obs[1][0]-obs[0][0], 5)
        self.assertEqual(squared_errors(TARGET, obs, (10, 20), (1, 0), (0, 1)), (1, 1))

    def test_shift_reorigin_from_feature_masks_error(self):
        self.assertEqual(squared_errors(TARGET, ((11, 20), (16, 20)), (11, 20), (1, 0), (0, 1)), (0, 0))

    def test_invalid_datum(self):
        for u, v in (((1, 0), (1, 0)), ((1, 0), (0, -1))):
            with self.assertRaises(ValueError):
                squared_errors(TARGET, TARGET, (0, 0), u, v)


if __name__ == "__main__":
    unittest.main(verbosity=2)
