import itertools
import unittest
from dataclasses import replace
from fractions import Fraction
from paper_cycle import GROUPS, ROWS, percentile, read_requests, wall

class Audit(unittest.TestCase):
    def test_named_exercise(self):
        self.assertEqual(wall(0, 100, GROUPS), ((48, 16, 12, 3, 9, 0, 11, 1), (20, 23, 9, 48)))
        self.assertEqual(read_requests(0, 100, ROWS),
                         dict(requests=12, normal=6, assisted=2, fail=1, unknown=3,
                              throughput_observed=Fraction(2, 25), p50=3, p95=6, max=6))
        self.assertEqual(read_requests(0, 100, ())["p95"], None)
    def test_grid_oracle(self):
        pool = tuple(itertools.combinations(range(-1, 5), 2))
        for a, b, c in itertools.product(pool, repeat=3):
            groups = {"P": (a,), "D": (b, a), "H": (c,)}
            masks = [0]*8
            buckets = [0]*4
            for i in range(4):
                p = i in range(*a)
                d = i in range(*a) or i in range(*b)
                h = i in range(*c)
                masks[p+2*d+4*h] += 1
                buckets[(p, d, h, True).index(True)] += 1
            self.assertEqual(wall(0, 4, groups), (tuple(masks), tuple(buckets)))
        self.assertEqual(wall(0, 4, {"P": ((0, 0), (5, 6)), "D": (), "H": ()}),
                         ((4, 0, 0, 0, 0, 0, 0, 0), (0, 0, 0, 4)))
    def test_order_oracle(self):
        for data in itertools.product((2, 3, 7), repeat=5):
            for k in (1, 2, 3, 4, 5):
                expected = min(x for x in set(data) if sum(v <= x for v in data) >= k)
                self.assertEqual(percentile(data, k, 5), expected)
    def test_invalid(self):
        for other in (ROWS[0], replace(ROWS[1], done_id="one"), replace(ROWS[1], end=100),
                      replace(ROWS[1], start=11), replace(ROWS[10], end=99)):
            with self.assertRaises(ValueError):
                read_requests(0, 100, (ROWS[0], other))
        with self.assertRaises(ValueError):
            wall(0, 4, {"P": ((4, 3),), "D": (), "H": ()})
