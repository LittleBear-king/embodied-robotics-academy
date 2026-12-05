from itertools import product
import unittest
from paper_orbits import STATES, compress


def independent_classes(labels, costs):
    # Check preservation from the adjacency graph of each diagonal relation.
    def admissible(step):
        buckets = {}
        for j, d in STATES:
            key = ((d-j) % 4, j % step)
            buckets.setdefault(key, set()).add((labels[j, d], costs[j, d]))
        return all(len(vals) == 1 for vals in buckets.values())
    step = next(s for s in (1, 2, 4) if admissible(s))
    bins = {}
    for j, d in STATES:
        bins.setdefault(((d-j) % 4, j % step), set()).add((j, d))
    return tuple(range(0, 4, step)), {frozenset(s) for s in bins.values()}


class PaperOrbits(unittest.TestCase):
    def test_named_trays(self):
        labels = {(j, d): (d-j) % 4 in (0, 1) for j, d in STATES}
        cost = {(j, d): (d-j) % 4 for j, d in STATES}
        h, cells = compress(labels, cost)
        self.assertEqual((h, len(cells)), ((0, 1, 2, 3), 4))
        self.assertEqual({p for p in cells if labels[p]}, {(0, 0), (0, 1)})
        fixed_window = {p: p[0] == 2 for p in STATES}
        self.assertEqual(compress(fixed_window, cost)[0], (0,))
        two_window = {p: p[0] % 2 == 0 for p in STATES}
        self.assertEqual(compress(two_window, cost)[0], (0, 2))
        self.assertEqual(compress(labels, {p: p[0] for p in STATES})[0], (0,))

    def test_independent_diagonal_classes(self):
        checked = 0
        for bits in product((False, True), repeat=8):
            for pattern in range(3):
                labels = {(j, d): (bits[2*((d-j) % 4)+j % 2] if pattern == 1 else
                                   bits[(d-j) % 4] if pattern == 0 else
                                   bits[((d-j) % 4)+4*(j == 3)])
                          for j, d in STATES}
                costs = {(j, d): (d-j) % 4 for j, d in STATES}
                h, got = compress(labels, costs)
                expected_h, expected_orbits = independent_classes(labels, costs)
                self.assertEqual((h, set(got.values())), (expected_h, expected_orbits))
                self.assertEqual(set().union(*got.values()), set(STATES))
                expanded = {p for r, orbit in got.items() if labels[r] for p in orbit}
                self.assertEqual(expanded, {p for p in STATES if labels[p]})
                self.assertEqual(sorted(set(costs[p] for p in expanded)),
                                 sorted(set(costs[p] for p in got if labels[p])))
                checked += 1
        self.assertEqual(checked, 768)

    def test_directed_features_not_a_line(self):
        labels = {(j, d): (d-j) % 4 == 1 for j, d in STATES}
        cost = {p: 0 for p in STATES}
        _, got = compress(labels, cost)
        self.assertNotEqual(got[(0, 1)], got[(0, 3)])
        self.assertTrue(labels[0, 1])
        self.assertFalse(labels[0, 3])

    def test_unknown_inputs_must_not_be_merged(self):
        f = {p: True for p in STATES}
        c = {p: 0 for p in STATES}
        with self.assertRaises(ValueError):
            compress({p: f[p] for p in STATES[:-1]}, c)
        with self.assertRaises(ValueError):
            compress(f, {**c, (1, 1): None})
