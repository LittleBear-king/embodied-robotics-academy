"""Synthetic integer interpretations only; standard library, no device I/O."""
from fractions import Fraction
from itertools import product
import unittest


def trace(top, compare, mode):
    if type(top) is not int or type(compare) is not int or top < 2 or not 0 <= compare <= top:
        raise ValueError("counter contract")
    if mode not in ("edge", "center"):
        raise ValueError("alignment")
    n = top if mode == "edge" else 2 * top
    return [(t, min(t, n - t) if mode == "center" else t,
             (min(t, n - t) if mode == "center" else t) < compare)
            for t in range(n)]


def boundaries(flags):
    return tuple(i for i, b in enumerate(flags) if b != flags[i - 1])


class Lab(unittest.TestCase):
    def test_gold(self):
        for mode, word, edges in (("edge", "1100", (0, 2)),
                                  ("center", "11000001", (2, 7))):
            b = [state for _, _, state in trace(4, 2, mode)]
            self.assertEqual("".join("1" if x else "0" for x in b), word)
            self.assertEqual(boundaries(b), edges)

    def test_same_period_and_endpoints(self):
        self.assertEqual(len(trace(8, 3, "edge")), len(trace(4, 2, "center")))
        self.assertEqual(sum(row[-1] for row in trace(8, 3, "edge")), 3)
        self.assertEqual(sum(row[-1] for row in trace(4, 2, "center")), 3)
        self.assertTrue(all(row[-1] for row in trace(4, 4, "edge")))
        self.assertFalse(trace(4, 4, "center")[4][-1])
        self.assertEqual(boundaries([x[-1] for x in trace(4, 0, "center")]), ())
        for args in ((1, 0, "edge"), (4, -1, "center"), (4, 5, "edge"),
                     (4, True, "edge"), (4, 2, "unknown")):
            with self.assertRaises(ValueError):
                trace(*args)

    def test_walk_oracle(self):
        m = 0
        for top, mode in product(range(2, 33), ("edge", "center")):
            for compare in range(top + 1):
                counters = []
                c, step = 0, 1
                for _ in range(top if mode == "edge" else 2 * top):
                    counters.append(c)
                    if mode == "edge":
                        c = (c + 1) % top
                    else:
                        if c in (0, top):
                            step = 1 if c == 0 else -1
                        c += step
                rows = trace(top, compare, mode)
                self.assertEqual([p for _, p, _ in rows], counters)
                flags = [b for _, _, b in rows]
                allowed = set(range(compare))
                self.assertEqual([i for i, c in enumerate(counters) if c in allowed],
                                 [i for i, b in enumerate(flags) if b])
                expected = compare if mode == "edge" else max(0, 2 * compare - 1)
                self.assertEqual(Fraction(sum(flags), len(flags)), Fraction(expected, len(flags)))
                m += 1
        self.assertEqual(m, 1116)


if __name__ == "__main__":
    unittest.main()
