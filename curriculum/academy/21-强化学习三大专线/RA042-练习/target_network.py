"""Exact classroom arithmetic only: no packages, blocks, or external data."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def hard(theta, gamma, alpha, period, count, start=0, phi=None):
    if period < 1 or start < 0 or count < 0:
        raise ValueError("invalid clock")
    theta = F(theta)
    phi = theta if phi is None else F(phi)
    out = []
    for tick in range(start + 1, start + count + 1):
        target = 1 + gamma * phi
        theta += alpha * (target - theta)
        if tick % period == 0:
            phi = theta
        out.append((theta, phi, target))
    return out


def blocks(theta, gamma, alpha, period, count):
    """Reference phase-zero evaluator using geometric blocks, not update steps."""
    out = []
    initial = F(theta)
    for i in range(count):
        m = i % period + 1
        target = 1 + gamma * initial
        decay = (1 - alpha) ** m
        online = decay * initial + (1 - decay) * target
        boundary = m == period
        out.append((online, online if boundary else initial, target))
        if boundary:
            initial = online
    return out


def soft(theta, phi, gamma, alpha, tau, count):
    out = []
    for _ in range(count):
        target = 1 + gamma * phi
        theta += alpha * (target - theta)
        phi += tau * (theta - phi)
        out.append((theta, phi, target))
    return out


def soft_reference(theta, phi, gamma, alpha, tau, count):
    # Evaluate online via start-weight/reward sum and target via EMA convolution.
    out = []
    origin = theta, phi
    for n in range(1, count + 1):
        targets = [1 + gamma * origin[1]] + [1 + gamma * row[1] for row in out]
        online = (1 - alpha) ** n * origin[0] + alpha * sum(
            (1 - alpha) ** (n - j) * y for j, y in enumerate(targets, 1))
        history = [row[0] for row in out] + [online]
        shadow = (1 - tau) ** n * origin[1] + tau * sum(
            (1 - tau) ** (n - j) * x for j, x in enumerate(history, 1))
        out.append((online, shadow, targets[-1]))
    return out


def targets(reward, gamma, mask, online, shadow, legal):
    if mask == 0:
        return reward, reward
    selected = max(legal, key=online.__getitem__)
    return reward + gamma * max(shadow[a] for a in legal), reward + gamma * shadow[selected]


A = G = F(1, 2)
HARD = hard(0, G, A, 2, 4)
PAIRS = targets(F(1), G, 1, (F(6), F(5), F(99)), (F(2), F(4), F(100)), (0, 1))
GRID = (F(0), F(1, 2), F(1))
DIS = (F(0), F(1, 2), F(3, 4))


def report():
    return dict(hard=list(map(lambda r: str(r[0]), HARD)),
                instant_last=str(hard(0, G, A, 1, 4)[-1][0]),
                soft_second=list(map(str, soft(F(0), F(0), G, A, F(1, 2), 2)[-1])),
                targets=list(map(str, PAIRS)), hard_grids=2 * 3 * 3 * 3 * 6,
                soft_grids=2 * 2 * 3 * 3 * 3 * 6)


class Test(unittest.TestCase):
    def test_hard_grid(self):
        for x, a, g, c, n in product((-1, 0), GRID, DIS, (1, 2, 3), range(6)):
            self.assertEqual(hard(x, g, a, c, n), blocks(x, g, a, c, n))

    def test_soft_grid(self):
        for x, z, a, g, t, n in product((F(-1), F(0)), (F(1), F(0)),
                                        GRID, DIS, GRID, range(6)):
            self.assertEqual(soft(x, z, g, a, t, n), soft_reference(x, z, g, a, t, n))

    def test_baseline(self):
        self.assertEqual(report()["hard"], ["1/2", "3/4", "17/16", "39/32"])
        self.assertEqual(report()["instant_last"], "175/128")
        self.assertEqual(report()["soft_second"], ["13/16", "17/32", "9/8"])

    def test_resume_clock_and_alias(self):
        theta, phi, _ = HARD[0]
        correct = hard(theta, G, A, 2, 2, 1, phi)
        counter_reset = hard(theta, G, A, 2, 2, 0, phi)
        self.assertEqual(correct, HARD[1:3])
        self.assertEqual(counter_reset[-1][0], F(7, 8))
        self.assertEqual(correct[-1][0], F(17, 16))
        self.assertNotEqual(hard(0, G, A, 1, 4), HARD)

    def test_action_and_end(self):
        self.assertEqual(PAIRS, (3, 2))
        self.assertEqual(targets(F(1), G, 0, (), (), ()), (1, 1))
        self.assertEqual(targets(F(1), G, 1, (F(6), F(5), F(99)),
                                 (F(2), F(4), F(100)), (0, 1, 2)), (51, 51))

    def test_frozen_wrong_target(self):
        self.assertEqual(hard(2, G, A, 200, 8, phi=0)[-1][0], F(257, 256))
        self.assertEqual(hard(2, G, A, 2, 8)[-1][0], F(2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
