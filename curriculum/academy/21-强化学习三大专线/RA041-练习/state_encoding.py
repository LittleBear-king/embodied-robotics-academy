"""Exact synthetic state abstraction and history tests. No external input."""
import json
import sys
import unittest
from fractions import Fraction as F
from itertools import product

STATES = tuple(product((-1, 1), (0, 1)))
ACTIONS = (-1, 1)
# Target indices: continue, good-terminal, bad-terminal.
ROWS = { (s, a): (F(1, 2), F(1, 2) if s[0] == a else F(0),
                   F(0) if s[0] == a else F(1, 2)) for s in STATES for a in ACTIONS }
REWARD = (0, 1, -1)


def collisions(encode, rows=ROWS):
    return tuple((s, t, a) for i, s in enumerate(STATES) for t in STATES[i + 1:]
                 if encode(s) == encode(t) for a in ACTIONS if rows[s, a] != rows[t, a])


def table(q, horizon, encode):
    q = F(q)
    weights = {-1: 1 - q, 1: q}
    groups = {}
    for sign, tint in STATES:
        z = encode((sign, tint))
        terms = groups.setdefault(z, {a: F(0) for a in ACTIONS})
        for action in ACTIONS:
            terms[action] += weights[sign] / 2 * sum(
                p * r for p, r in zip(ROWS[((sign, tint), action)], REWARD))
    # Re-draw sign on every continuation; prior stays the same, independent of action.
    return (sum(max(v.values()) for v in groups.values())
            * (1 - F(1, 4) ** horizon) / F(3, 4))


def path_reference(q, horizon, encode):
    # Enumerate every deterministic encoding->action map; evaluate by recursion.
    keys = tuple(dict.fromkeys(map(encode, STATES)))
    def rollout(policy, n):
        if n == 0:
            return F(0)
        tail = rollout(policy, n - 1)
        return sum((q if s[0] == 1 else 1 - q) / 2
                   * ((1 if policy[encode(s)] == s[0] else -1) + tail / 2) / 2
                   for s in STATES)
    return max(rollout(dict(zip(keys, aa)), horizon)
               for aa in product(ACTIONS, repeat=len(keys)))


def full(s):
    return s[0]


def blind(_s):
    return 0


def history(s):
    # Current position is 0 and predecision previous position is -sign.
    prev, now = -s[0], 0
    return now - prev


def source_pair(prev, now, valid):
    return (now - prev, 1) if valid else (0, 0)


def results():
    return dict(full_h3=str(table(F(1, 2), 3, full)),
                blind_h3=str(table(F(1, 2), 3, blind)),
                blind_shift_h3=str(table(F(3, 4), 3, blind)),
                collision_full=len(collisions(full)),
                collision_blind=len(collisions(blind)),
                collision_history=len(collisions(history)),
                independently_compared=5 * 5 * 3)


class Offline(unittest.TestCase):
    def test_exact_grid(self):
        for i, n, encode in product(range(5), range(5), (full, blind, history)):
            self.assertEqual(table(F(i, 4), n, encode), path_reference(F(i, 4), n, encode))

    def test_collisions(self):
        self.assertEqual((len(collisions(full)), len(collisions(blind)), len(collisions(history))),
                         (0, 8, 0))

    def test_nontrivial_values(self):
        self.assertEqual(results(), dict(full_h3="21/32", blind_h3="0", blind_shift_h3="21/64",
                                         collision_full=0, collision_blind=8,
                                         collision_history=0, independently_compared=75))

    def test_missing_distinct_from_zero(self):
        self.assertEqual(source_pair(0, 0, True), (0, 1))
        self.assertEqual(source_pair(0, 0, False), (0, 0))
        self.assertEqual(source_pair(-1, 0, True), (1, 1))
        self.assertEqual(source_pair(0, -1, True), (-1, 1))

    def test_terminal_identification(self):
        # Uniformly retaining total terminal probability still fails reward law witness.
        x, y = ROWS[((-1, 0), -1)], ROWS[((1, 0), -1)]
        self.assertEqual(sum(x[1:]), sum(y[1:]))
        self.assertNotEqual(x, y)

    def test_tint_relevance_changes(self):
        rows = dict(ROWS)
        rows[(-1, 1), -1] = (F(1, 2), F(0), F(1, 2))
        self.assertEqual(collisions(full, rows), (((-1, 0), (-1, 1), -1),))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(results(), sort_keys=True))
    else:
        unittest.main()
