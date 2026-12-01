"""Synthetic two-dimensional scan math. Offline, no map or device I/O."""
from math import exp, isclose
import sys
import unittest

OBSTACLES = ((0, 2), (1, 2), (0, 3), (2, 4),
             (10, 2), (11, 2), (10, 3), (11, 4))
SCAN = ((0, 2), (1, 2), (0, 3), (2, 4))
COMMON = SCAN[:3]
POSES = {"true": (0, 0, 0), "manual-offset": (1, 0, 0),
         "similar-junction": (10, 0, 0), "unknown-support": (16, 0, 0)}


def transform(point, pose):
    x, y = point
    dx, dy, turns = pose
    rx, ry = ((x, y), (-y, x), (-x, -y), (y, -x))[turns % 4]
    return rx+dx, ry+dy


def compare(pose, scan=SCAN):
    pts = [transform(p, pose) for p in scan]
    if not pts:
        return "missing-scan", ()
    if any(not (-2 <= x <= 16 and 0 <= y <= 7) for x, y in pts):
        return "unknown-support", ()
    sq_dist = tuple(min((x-u)**2+(y-v)**2 for u, v in OBSTACLES) for x, y in pts)
    return "comparable", sq_dist


def weights(poses=POSES, scan=SCAN, sigma=1.0):
    if not 0 < sigma < float("inf"):
        raise ValueError("positive finite synthetic sigma required")
    scale = 2*sigma*sigma
    if not 0 < scale < float("inf"):
        raise ValueError("synthetic scale outside numeric range")
    scores = {}
    for name, pose in poses.items():
        state, sq = compare(pose, scan)
        if state == "comparable":
            scores[name] = -sum(sq)/scale
    if not scores:
        return {}
    peak = max(scores.values())
    stable = {name: exp(v-peak) for name, v in scores.items()}
    normalizer = sum(stable.values())
    return {name: v/normalizer for name, v in stable.items()}


class Test(unittest.TestCase):
    def test_manual_distances_and_signed_transform(self):
        self.assertEqual(compare(POSES["true"]), ("comparable", (0, 0, 0, 0)))
        self.assertEqual(compare(POSES["manual-offset"]), ("comparable", (0, 1, 1, 1)))
        self.assertEqual(compare(POSES["similar-junction"]), ("comparable", (0, 0, 0, 1)))
        self.assertEqual(transform((2, 4), (5, 7, 1)), (1, 9))

    def test_unknown_not_scored_and_empty_is_unavailable(self):
        self.assertEqual(compare(POSES["unknown-support"]), ("unknown-support", ()))
        self.assertEqual(compare(POSES["true"], ()), ("missing-scan", ()))
        self.assertNotIn("unknown-support", weights())
        self.assertEqual(weights({"unsupported": POSES["unknown-support"]}), {})

    def test_repeated_junction_tied_until_distinctive_point(self):
        ambiguous = weights(scan=COMMON)
        self.assertEqual(ambiguous["true"], ambiguous["similar-junction"])
        full = weights()
        self.assertGreater(full["true"], full["similar-junction"])
        self.assertGreater(full["similar-junction"], full["manual-offset"])
        self.assertTrue(isclose(full["similar-junction"]/full["true"], exp(-0.5)))
        self.assertTrue(isclose(sum(full.values()), 1.0))

    def test_sharpness_depends_on_assumed_noise_not_new_data(self):
        self.assertGreater(weights(sigma=0.5)["true"], weights(sigma=2.0)["true"])
        with self.assertRaises(ValueError):
            weights(sigma=0.0)
        with self.assertRaises(ValueError):
            weights(sigma=1e-300)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, pose in POSES.items():
            print(name, compare(pose))
        print("common only", weights(scan=COMMON))
        print("all covered points", weights())
