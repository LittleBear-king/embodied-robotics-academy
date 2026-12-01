"""Offline synthetic identifiability, not a VIO implementation."""
import sys
import unittest

import numpy as np


THETA = np.array([2.5, 1.2, -9.7, .18, -.09])
VALID = ("static", "translation", "turn", "combined", "weak", "constant")
POSITIONS = np.array([[0., 0.], [.2, .1], [.55, .12], [.7, .5],
                      [.8, .6], [.6, .9], [.4, .8], [.6, .7]])
ANGLES = np.array([0., .5, -.35, .7, -.15, .25])


def body_rotation(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, s], [-s, c]])


def records(case):
    if case not in VALID:
        raise ValueError("unknown motion")
    time = np.arange(8) * .5
    pos = POSITIONS.copy()
    if case in ("static", "turn"):
        pos[:] = 0
    elif case == "constant":
        pos = .5 * time[:, None] ** 2 * np.array([.6, -.4])
    angles = ANGLES.copy()
    if case in ("static", "translation"):
        angles[:] = 0
    if case == "weak":
        angles *= 1e-4
        pos *= 1e-4
    acc = np.diff(pos, n=2, axis=0) / .5**2
    # Independent scalar sensor equations, no use of design matrix here.
    u, w = THETA[0] * acc.T - THETA[1:3, None]
    c, s = np.cos(angles), np.sin(angles)
    sensor = np.column_stack((c*u+s*w+THETA[3], -s*u+c*w+THETA[4]))
    return angles, acc, sensor


def matrix(angles, acc):
    # Move measured specific force into W: R f = a_bar*s - g + R b.
    blocks = []
    for angle, a in zip(angles, acc, strict=True):
        r = body_rotation(angle).T
        blocks.append(np.column_stack((a, -np.eye(2), r)))
    return np.vstack(blocks)


def y_world(angles, sensor):
    return np.concatenate([body_rotation(t).T @ f
                           for t, f in zip(angles, sensor, strict=True)])


def fit(case, perturb=False):
    angles, acc, sensor = records(case)
    # Two last centered samples not used by fit; their positions derive
    # from the same trajectory, so this isn't an independent trajectory.
    m = matrix(angles, acc)[:8]
    y = y_world(angles, sensor)[:8]
    if perturb:
        y = y + np.tile([.003, -.002], 4)
        y[3] += .005
    estimate, _, rank, sv = np.linalg.lstsq(m, y, rcond=1e-10)
    condition = sv[0] / sv[-1] if rank == 5 else np.inf
    hold = matrix(angles, acc)[8:] @ estimate - y_world(angles, sensor)[8:]
    return estimate, rank, condition, np.linalg.norm(hold)


class Check(unittest.TestCase):
    def test_hand_static(self):
        t, a, f = records("static")
        np.testing.assert_allclose(f[0], [-1.02, 9.61])
        np.testing.assert_allclose(matrix(t, a)[0], [0, -1, 0, 1, 0])
        np.testing.assert_allclose(matrix(t, a)[1], [0, 0, -1, 0, 1])

    def test_rank_table(self):
        expected = [2, 3, 4, 5, 5, 4]
        self.assertEqual([fit(k)[1] for k in VALID], expected)

    def test_explicit_nulls(self):
        axes = ([0, 1, 0, 1, 0], [1, 0, 0, 0, 0], [1, .6, -.4, 0, 0])
        for k, delta in zip(("static", "turn", "constant"), axes, strict=True):
            t, a, _ = records(k)
            np.testing.assert_allclose(matrix(t, a) @ delta, 0, atol=1e-14)

    def test_combined_truth_and_heldout(self):
        estimate, rank, condition, hold = fit("combined")
        self.assertEqual(rank, 5)
        self.assertLess(condition, 20)
        np.testing.assert_allclose(estimate, THETA, atol=1e-12)
        self.assertLess(hold, 1e-12)

    def test_weak_is_full_rank_not_ready(self):
        x, _, cond, _ = fit("weak", True)
        self.assertGreater(cond, 1e4)
        self.assertGreater(np.linalg.norm(x - THETA), 1)
        self.assertLess(np.linalg.norm(fit("combined", True)[0] - THETA), .02)

    def test_false_confidence(self):
        estimate, _, _, hold = fit("static")
        self.assertAlmostEqual(estimate[0], 0)
        self.assertLess(hold, 1e-12)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif sys.argv[1:]:
        raise SystemExit("usage: excitation.py [--test]")
    else:
        for name in VALID:
            v, r, c, h = fit(name)
            err = np.linalg.norm(fit(name, True)[0] - THETA)
            print(f"{name:11} rank={r} condition={c:.3g} "
                  f"scale={v[0]:.4f} heldout={h:.2e} perturbed_error={err:.3g}")
