"""Synthetic hand-eye observability demonstration; NumPy only."""
import numpy as np
import math
import unittest

EPS = 1e-9


def skew(v):
    x, y, z = v
    return np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])


def pose(axis, deg, translation=(0., 0., 0.)):
    a = np.asarray(axis, dtype=float)
    w = skew(a / np.linalg.norm(a))
    theta = math.radians(deg)
    T = np.eye(4)
    T[:3, :3] = np.eye(3) + math.sin(theta)*w + (1-math.cos(theta))*(w @ w)
    T[:3, 3] = translation
    return T


def inverse(T):
    U = np.eye(4)
    U[:3, :3] = T[:3, :3].T
    U[:3, 3] = -U[:3, :3] @ T[:3, 3]
    return U


def log_rotation(R):
    theta = math.acos(np.clip((np.trace(R)-1)/2, -1, 1))
    if not 1e-6 < theta < math.pi-1e-6:
        raise ValueError("fixture log excludes identity/near pi")
    a = np.array([R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]])
    return theta/(2*math.sin(theta))*a


TRUTH = pose((1, 2, 3), 37, (.031, -.022, .049))
ALTERNATIVE = pose((0, 0, 1), 55, (0, 0, .08)) @ TRUTH


def pairs(specs):
    out = []
    for axis, angle in specs:
        A = pose(axis, angle)
        B = inverse(TRUTH) @ A @ TRUTH
        out.append((A, B))
    return out


SINGLE = pairs([((0, 0, 1), 20), ((0, 0, 1), 35), ((0, 0, 1), -50)])
MULTI = pairs([((0, 0, 1), 20), ((1, 0, 0), 35), ((1, 1, 0), -50)])
SOFT = pairs([((0, 0, 1), 20), ((.001, 0, 1), 35), ((0, -.001, 1), -50)])
HOLD = pairs([((1, 2, 0), 29), ((2, -1, 1), -42)])


def relative_pairs(G, C):
    return [(inverse(G[i+1]) @ G[i], C[i+1] @ inverse(C[i]))
            for i in range(len(G)-1)]


def trans_design(data):
    return np.vstack([A[:3, :3] - np.eye(3) for A, _ in data])


def diagnostics(data):
    left_logs = np.array([log_rotation(A[:3, :3]) for A, _ in data])
    rigid_linear = np.vstack([skew(v) for v in left_logs])
    return (np.linalg.svd(rigid_linear, compute_uv=False),
            np.linalg.svd(trans_design(data), compute_uv=False))


def fit(data):
    rot_sv, trans_sv = diagnostics(data)
    if min(rot_sv[-1], trans_sv[-1]) < EPS:
        raise ValueError("rank deficient fixture; refusing arbitrary representative")
    L = np.array([log_rotation(A[:3, :3]) for A, _ in data]).T
    W = np.array([log_rotation(B[:3, :3]) for _, B in data]).T
    U, _, Vt = np.linalg.svd(L @ W.T)
    S = np.diag([1., 1., np.linalg.det(U @ Vt)])
    R = U @ S @ Vt
    rhs = np.hstack([R @ B[:3, 3] - A[:3, 3] for A, B in data])
    X = np.eye(4)
    X[:3, :3] = R
    X[:3, 3] = np.linalg.lstsq(trans_design(data), rhs, rcond=None)[0]
    return X


def residual(data, X):
    errs = [inverse(A @ X) @ (X @ B) for A, B in data]
    angle_deg = [math.degrees(math.acos(np.clip((np.trace(T[:3, :3])-1)/2, -1, 1))) for T in errs]
    shift_mm = [1000*np.linalg.norm(T[:3, 3]) for T in errs]
    return max(angle_deg), max(shift_mm)


class Verification(unittest.TestCase):
    def test_frame_pairs_from_absolute_poses(self):
        Y = pose((1, -1, 2), -51, (.27, .43, .61))
        G = [pose((1, 0, 0), 12, (.2, .1, .5)), pose((0, 1, 1), -30, (.1, -.2, .3)),
             pose((1, 2, -1), 50, (-.2, .1, .6))]
        C = [inverse(TRUTH) @ inverse(T) @ Y for T in G]
        for A, B in relative_pairs(G, C):
            np.testing.assert_allclose(A @ TRUTH, TRUTH @ B, atol=1e-12)
        np.testing.assert_allclose(fit(relative_pairs(G, C)), TRUTH, atol=1e-12)

    def test_common_axis_rank_and_family(self):
        s, t = diagnostics(SINGLE)
        self.assertEqual(np.count_nonzero(s > EPS), 2)
        self.assertEqual(np.count_nonzero(t > EPS), 2)
        for angle, height in [(0, 0), (55, .08), (-67, -.031)]:
            X = pose((0, 0, 1), angle, (0, 0, height)) @ TRUTH
            self.assertLess(residual(SINGLE, X)[0], 1e-5)
            self.assertLess(residual(SINGLE, X)[1], 1e-9)
        with self.assertRaisesRegex(ValueError, "rank"):
            fit(SINGLE)

    def test_same_axis_holdout_is_not_independent_excitation(self):
        self.assertLess(residual(pairs([((0, 0, 1), 75)]), ALTERNATIVE)[0], 1e-5)
        self.assertLess(residual(pairs([((0, 0, 1), 75)]), ALTERNATIVE)[1], 1e-9)
        angle, shift = residual(HOLD, ALTERNATIVE)
        self.assertGreater(angle, 20)
        self.assertGreater(shift, 20)

    def test_multiaxis_recovers_pose_and_holdout(self):
        s, t = diagnostics(MULTI)
        self.assertTrue(min(s[-1], t[-1]) > .4)
        X = fit(MULTI)
        np.testing.assert_allclose(X, TRUTH, atol=1e-12)
        self.assertLess(residual(HOLD, X)[0], 1e-5)
        self.assertLess(residual(HOLD, X)[1], 1e-9)

    def test_full_rank_can_be_weak(self):
        s, t = diagnostics(SOFT)
        self.assertTrue(EPS < min(s[-1], t[-1]) < .002)
        self.assertGreater(max(s[0]/s[-1], t[0]/t[-1]), 1_000)

    def test_log_scope(self):
        for deg in (0, 180):
            with self.assertRaises(ValueError):
                log_rotation(pose((1, 0, 0), deg)[:3, :3])


if __name__ == "__main__":
    for label, d in (("single", SINGLE), ("multi", MULTI), ("near single", SOFT)):
        print(label, *diagnostics(d), flush=True)
    for label, d, X in (("false candidate train", SINGLE, ALTERNATIVE),
                         ("false candidate holdout", HOLD, ALTERNATIVE),
                         ("multiaxis solution holdout", HOLD, fit(MULTI))):
        print(label, "max deg, mm", residual(d, X), flush=True)
    unittest.main(verbosity=2)
