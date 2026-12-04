"""Finite invented rows only; exact capacity and replay calculations."""
import json
import sys
import unittest
from collections import deque
from fractions import Fraction as F
from itertools import combinations, product
from math import comb


def ref_windows(flags, cap):
    return [tuple(range(max(0, t - cap + 1), t + 1)) for t in range(len(flags))]


def queue_windows(flags, cap):
    q = deque(maxlen=cap)
    out = []
    for i, _ in enumerate(flags):
        q.append(i)
        out.append(tuple(q))
    return out


def hits(n, m, k):
    replacement = 1 - F(n - m, n) ** k
    distinct = 1 - F(comb(n - m, k), comb(n, k))
    return replacement, distinct


def explicit(n, m, k):
    traces = tuple(product(range(n), repeat=k))
    sets = tuple(combinations(range(n), k))
    return tuple(F(sum(any(x < m for x in row) for row in rows), len(rows))
                 for rows in (traces, sets))


def last(flags, cap):
    ids = queue_windows(flags, cap)[-1]
    return dict(ids=ids, rare=str(F(sum(flags[i] for i in ids), len(ids))),
                ages=[len(flags) - 1 - i for i in ids])


def lifetime(cap, updates, batch):
    # Replace tick inserts one row, then all microbatch draws for that tick.
    windows = queue_windows((0,) * (2 * cap + 1), cap)
    return sum(F(updates * batch, len(w)) for w in windows if cap in w)


def report():
    return dict(short=last((0, 0, 1, 0, 0, 0), 2),
                wide=last((0, 0, 1, 0, 0, 0), 4),
                hits=list(map(str, hits(4, 1, 2))),
                life=[str(lifetime(c, 2, 3)) for c in (1, 2, 4, 8)],
                schedules=[str(2 * F(1, 2)), str(2 * F(1, 4))],
                finite_cases=sum((n + 1) ** 2 for n in range(1, 6)))


class Tests(unittest.TestCase):
    def test_queue(self):
        for n, c in product(range(1, 13), range(1, 13)):
            flags = (0,) * n
            self.assertEqual(queue_windows(flags, c), ref_windows(flags, c))

    def test_draws(self):
        for n in range(1, 6):
            for m, k in product(range(n + 1), repeat=2):
                self.assertEqual(hits(n, m, k), explicit(n, m, k))

    def test_regime(self):
        r = report()
        self.assertEqual(r["short"], dict(ids=(4, 5), rare="0", ages=[1, 0]))
        self.assertEqual(r["wide"], dict(ids=(2, 3, 4, 5), rare="1/4", ages=[3, 2, 1, 0]))
        self.assertEqual(r["hits"], ["7/16", "1/2"])

    def test_lifetime(self):
        for c, u, b in product(range(1, 10), range(4), range(1, 6)):
            self.assertEqual(lifetime(c, u, b), u * b)
        self.assertEqual(report()["life"], ["6"] * 4)

    def test_phase(self):
        # Same two optimized draws, different placement in stream.
        flags = (0, 1, 0, 0)
        w = queue_windows(flags, 4)
        early, late = (2 * F(sum(flags[i] for i in w[t]), len(w[t])) for t in (1, 3))
        self.assertEqual((early, late), (F(1), F(1, 2)))

    def test_order(self):
        # Same count/weight totals and capacity, unequal final support.
        flags = (0, 1, 1, 0, 0, 0)
        self.assertEqual(last(flags, 3)["rare"], "0")
        self.assertEqual(last(tuple(reversed(flags)), 3)["rare"], "2/3")


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
