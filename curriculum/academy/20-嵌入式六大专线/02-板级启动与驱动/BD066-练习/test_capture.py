import unittest
from fractions import Fraction
from capture import lifts, evaluate

class CaptureTests(unittest.TestCase):
    def test_wraps_and_witness(self):
        self.assertEqual(lifts(14, 2, 16, 0, 35), (4, 20))
        self.assertEqual(lifts(14, 2, 16, 0, 40, 2), (20,))
        self.assertEqual(lifts(14, 2, 16, 0, 19, 2), ())
        self.assertEqual(lifts(7, 7, 16, 0, 33), (0, 16, 32))
        self.assertEqual(lifts(7, 7, 16, 1, 16), (16,))
        self.assertEqual(lifts(15, 0, 16, 1, 1, 1), (1,))

    def test_independent_forward_grid(self):
        count = 0
        for m in (2, 3, 5, 16):
            for a in range(m):
                for b in range(m):
                    for lo, hi in ((0, 0), (0, m-1), (m-1, m+1), (1, 3*m), (2*m, 3*m+2)):
                        for wraps in (None, 0, 1, 2, 3):
                            expected = []
                            for elapsed in range(lo, hi+1):
                                value, turns = a, 0
                                for _ in range(elapsed):
                                    value += 1
                                    if value == m:
                                        value, turns = 0, turns+1
                                if value == b and (wraps is None or turns == wraps):
                                    expected.append(elapsed)
                            self.assertEqual(lifts(a, b, m, lo, hi, wraps), tuple(expected))
                            count += 1
        self.assertEqual(count, 7350)

    def test_semantic_gates(self):
        left = ("timer-A", "era-1", "rising", 14)
        right = ("timer-A", "era-1", "rising", 2)
        self.assertEqual(evaluate(left, right, 16, (1, 15), True, Fraction(3, 2)), ("period", (4,), Fraction(6)))
        self.assertEqual(evaluate(left, right, 16, (1, 15), True), ("ticks-only", (4,), None))
        self.assertEqual(evaluate(left, right, 16, (1, 15), None), ("span-only", (4,), None))
        self.assertEqual(evaluate(left, right, 16, (1, 21), True), ("ambiguous", (4, 20), None))
        self.assertEqual(evaluate(left, right, 16, (1, 2), True), ("inconsistent", (), None))
        self.assertEqual(evaluate(left, ("timer-A", "era-2", "rising", 2), 16, (1, 15), True), ("unmatched", (), None))
        self.assertEqual(evaluate(left, ("timer-A", "era-1", "falling", 2), 16, (1, 15), True), ("unmatched", (), None))
        self.assertEqual(evaluate(left, right, 16, None, True), ("no-bound", (), None))
        self.assertEqual(evaluate(left, left, 16, (0, 2), True), ("unresolved-zero", (0,), None))

    def test_invalid_contract(self):
        for args in ((-1,2,16,0,15), (1,16,16,0,15), (1,1,1,0,15),
                     (1,1,16,3,2), (1,1,16,0,1,-1), (True,1,16,0,2)):
            with self.assertRaises(ValueError):
                lifts(*args)
