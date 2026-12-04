"""Inert logical ranges; no hardware, real clock, external commands or I/O."""
from fractions import Fraction
from itertools import product
import unittest


def qualifying(n, hi_loss, lo_loss, hi_min, lo_min, mode):
    raw = n, hi_loss, lo_loss, hi_min, lo_min
    if any(type(v) is not int for v in raw) or not (
            n >= 2 and min(hi_loss, lo_loss) >= 0 and min(hi_min, lo_min) >= 1):
        raise ValueError("contract")
    if mode not in ("edge", "center"):
        raise ValueError("mode")
    p = n if mode == "edge" else 2*n
    a, b = hi_loss + hi_min, p - lo_loss - lo_min
    rows = []
    for compare in range(n+1):
        k = compare if mode == "edge" else max(0, 2*compare-1)
        if a <= k <= b:
            rows.append((compare, Fraction(k, p), k-hi_loss, p-k-lo_loss))
    return rows


def ring_parts(flags):
    if len(set(flags)) != 2:
        return None
    start = next(i for i, f in enumerate(flags) if f and not flags[i-1])
    rotated = flags[start:] + flags[:start]
    hi = rotated.index(False)
    if any(rotated[hi:]):
        raise AssertionError("not a single pulse")
    return list(range(hi)), list(range(len(rotated)-hi))


class Lab(unittest.TestCase):
    def test_gold_and_gaps(self):
        rows = qualifying(12, 1, 2, 2, 2, "edge")
        self.assertEqual(rows[0], (3, Fraction(1, 4), 2, 7))
        self.assertEqual(rows[-1], (8, Fraction(2, 3), 7, 2))
        rows = qualifying(6, 1, 2, 2, 2, "center")
        self.assertEqual(rows, [(2, Fraction(1,4), 2, 7),
                                (3, Fraction(5,12), 4, 5),
                                (4, Fraction(7,12), 6, 3)])
        self.assertEqual(qualifying(12, 1, 2, 3, 6, "edge"), [(4, Fraction(1,3), 3, 6)])
        self.assertEqual(qualifying(6, 1, 2, 3, 6, "center"), [])
        self.assertEqual(qualifying(12, 4, 4, 3, 3, "edge"), [])

    def test_bad(self):
        for args in [(1, 0, 0, 1, 1, "edge"), (2, False, 0, 1, 1, "center"),
                     (4, -1, 0, 1, 1, "edge"), (4, 0, 0, 0, 1, "edge"),
                     (4, 0, 0, 1, 1, "other")]:
            with self.assertRaises(ValueError):
                qualifying(*args)

    def test_independent_run_scan(self):
        ncase = 0
        for n, mode, hl, ll, hm, lm in product(range(2,11), ("edge","center"),
                                               range(3), range(3), range(1,4), range(1,4)):
            counter = list(range(n))
            if mode == "center":
                counter += list(range(n,0,-1))
            expected = []
            for compare in range(n+1):
                parts = ring_parts([x < compare for x in counter])
                if parts is None:
                    continue
                h, l = parts
                h_res, l_res = len(h[hl:]), len(l[ll:])
                if hm <= h_res and lm <= l_res:
                    expected.append((compare, Fraction(len(h),len(counter)),h_res,l_res))
            self.assertEqual(qualifying(n, hl, ll, hm, lm, mode), expected)
            ncase += 1
        self.assertEqual(ncase, 1458)


if __name__ == "__main__":
    unittest.main()
