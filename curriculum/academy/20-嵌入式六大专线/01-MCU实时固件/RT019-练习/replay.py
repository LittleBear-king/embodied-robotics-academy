"""Pure integer synthetic trace; nothing is applied to a device."""
from itertools import product
import unittest


def decide(src, enq, take, commit, ttl, same_clock=True):
    if ttl < 0 or not 0 <= enq <= take <= commit:
        return "invalid", None
    if not same_clock or src is None:
        return "unknown", None
    lo, hi = src
    if not 0 <= lo <= hi <= enq:
        return "invalid", None
    youngest, oldest = commit - hi, commit - lo
    age = youngest, oldest
    if oldest <= ttl:
        return "accept", age
    if youngest > ttl:
        return "expired", age
    return "uncertain", age


def replay(rows, ttl):
    audit, output = [], []
    for name, src, enq, take, commit, same_clock in rows:
        verdict, age = decide(src, enq, take, commit, ttl, same_clock)
        audit.append((name, commit, verdict, age))
        if verdict == "accept":
            output.append((name, commit))
    return audit, output


class Lab(unittest.TestCase):
    def test_trace(self):
        rows = [
            ("edge", (3, 3), 5, 6, 10, True),
            ("post-take", (3, 3), 5, 6, 11, True),
            ("cross", (4, 6), 7, 8, 12, True),
            ("missing", None, 5, 6, 11, True),
            ("foreign", (3, 3), 5, 6, 10, False),
            ("future", (6, 7), 6, 6, 10, True),
        ]
        self.assertEqual(replay(rows, 7), ([
            ("edge", 10, "accept", (7, 7)),
            ("post-take", 11, "expired", (8, 8)),
            ("cross", 12, "uncertain", (6, 8)),
            ("missing", 11, "unknown", None),
            ("foreign", 10, "unknown", None),
            ("future", 10, "invalid", None),
        ], [("edge", 10)]))

    def test_zeros_and_order(self):
        self.assertEqual(decide((0, 0), 0, 0, 0, 0), ("accept", (0, 0)))
        self.assertEqual(decide((0, 0), 0, 0, 1, 0), ("expired", (1, 1)))
        self.assertEqual(decide((0, 0), 2, 1, 3, 4), ("invalid", None))
        self.assertEqual(decide((2, 1), 2, 2, 3, 4), ("invalid", None))
        self.assertEqual(decide(None, 1, 1, 1, -1), ("invalid", None))

    def test_exhaustive_small_paper_counter(self):
        n = 0
        for lo, hi, enq, take, commit, ttl in product(range(5), repeat=6):
            if not lo <= hi <= enq <= take <= commit:
                continue
            ages = sorted(commit - source for source in range(lo, hi + 1))
            passing = sum(age <= ttl for age in ages)
            expected = "accept" if passing == len(ages) else "expired" if passing == 0 else "uncertain"
            self.assertEqual(decide((lo, hi), enq, take, commit, ttl),
                             (expected, (ages[0], ages[-1])))
            n += 1
        self.assertEqual(n, 630)


if __name__ == "__main__":
    unittest.main()
