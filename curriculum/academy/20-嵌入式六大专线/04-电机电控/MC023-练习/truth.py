"""Pure symbolic truth table. Nothing is connected to hardware."""
from itertools import product
import unittest


def concrete(reference, enabled, blank, invert_a, invert_b, idle):
    if not enabled:
        return False, False, *idle
    a, b = (False, False) if blank else (reference, not reference)
    return a, b, int(a ^ invert_a), int(b ^ invert_b)


def possible(reference, enabled, blank, invert_a, invert_b, idle):
    raw = (reference, enabled, blank, invert_a, invert_b)
    if any(v is not None and type(v) is not bool for v in raw):
        raise ValueError("logic input")
    if len(idle) != 2 or any((type(v) is not int or v not in (0, 1)) and v != "Z"
                             for v in idle):
        raise ValueError("idle symbol")
    options = [(False, True) if v is None else (v,) for v in raw]
    return frozenset(concrete(*row, idle) for row in product(*options))


class Lab(unittest.TestCase):
    def test_gold(self):
        for r, e, b, expected in (
            (0, 0, 0, (False, False, "Z", 1)),
            (1, 0, 1, (False, False, "Z", 1)),
            (0, 1, 0, (False, True, 0, 0)),
            (1, 1, 0, (True, False, 1, 1)),
            (0, 1, 1, (False, False, 0, 1)),
            (1, 1, 1, (False, False, 0, 1)),
        ):
            self.assertEqual(possible(bool(r), bool(e), bool(b), False, True, ("Z", 1)),
                             {expected})

    def test_unknown_and_bad(self):
        self.assertEqual(possible(None, True, False, False, False, (0, 0)),
                         {(True, False, 1, 0), (False, True, 0, 1)})
        self.assertEqual(possible(None, False, None, None, None, ("Z", "Z")),
                         {(False, False, "Z", "Z")})
        opts = possible(True, None, None, False, False, (0, 0))
        self.assertEqual(opts, {(False, False, 0, 0), (True, False, 1, 0)})
        for args in [(1, True, False, False, False, (0, 0)),
                     (True, True, False, False, False, ("X", 0)),
                     (True, True, False, False, False, (False, 0)),
                     (True, True, False, False, False, (0,))]:
            with self.assertRaises(ValueError):
                possible(*args)

    def test_cover_by_classes(self):
        n = 0
        for raw in product((False, True, None), repeat=5):
            r, e, b, ia, ib = raw
            for idle in product((0, 1, "Z"), repeat=2):
                # Class rectangles, including permissions of both logical outputs.
                expected = set()
                if e is not True:
                    expected.add((False, False, *idle))
                if e is not False:
                    for aa, bb, admitted in (
                        (0, 0, b is not False),
                        (0, 1, b is not True and r is not True),
                        (1, 0, b is not True and r is not False),
                    ):
                        if not admitted:
                            continue
                        levels_a = (0, 1) if ia is None else ((1-aa if ia else aa),)
                        levels_b = (0, 1) if ib is None else ((1-bb if ib else bb),)
                        expected.update((bool(aa), bool(bb), x, y)
                                        for x, y in product(levels_a, levels_b))
                got = possible(*raw, idle)
                self.assertEqual(got, expected)
                self.assertTrue(all(not (a and b) for a, b, _, _ in got))
                n += 1
        self.assertEqual(n, 2187)


if __name__ == "__main__":
    unittest.main()
