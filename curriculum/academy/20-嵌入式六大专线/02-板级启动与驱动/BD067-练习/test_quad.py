import itertools
import unittest
from quad import delta, audit

STATES = tuple(itertools.product((0, 1), repeat=2))


def oracle(a, b):
    if a == b:
        return 0
    if a[0] != b[0] and a[1] != b[1]:
        return None
    if a[0] != b[0]:
        return 1 if b[0] != b[1] else -1
    return 1 if b[0] == b[1] else -1


class TestQuad(unittest.TestCase):
    def test_sixteen(self):
        for a, b in itertools.product(STATES, repeat=2):
            d = oracle(a, b)
            self.assertEqual(delta(a, b), d)
            inverse = None if d is None else -d
            self.assertEqual(delta(a[::-1], b[::-1]), inverse)
            self.assertEqual(delta(b, a), inverse)
            self.assertEqual(delta(tuple(1-x for x in a), tuple(1-x for x in b)), d)

    def test_independent_paths(self):
        count = 0
        for length in range(1, 7):
            for path in itertools.product(STATES, repeat=length):
                expected = [oracle(a, b) for a, b in zip(path, path[1:])]
                n = expected.count(None)
                subtotal = sum(x for x in expected if x is not None)
                self.assertEqual(audit(path, True),
                                 (subtotal, n, len(expected), subtotal if length >= 2 and n == 0 else None))
                self.assertEqual(audit(path, None), (subtotal, n, len(expected), None))
                count += 1
        self.assertEqual(count, 5460)

    def test_counterexamples(self):
        a,b,c,d=(0,0),(1,0),(1,1),(0,1)
        self.assertEqual(audit((a,b,c,d,a), True), (4,0,4,4))
        self.assertEqual(audit((a,d,c,b,a), True), (-4,0,4,-4))
        self.assertEqual(audit((a,b,a), True), (0,0,2,0))
        self.assertEqual(audit((a,c,d), True), (1,1,2,None))
        self.assertEqual(audit((a,a), False), (0,0,1,None))
        self.assertEqual(audit((a,), True), (0,0,0,None))

    def test_invalid_input(self):
        for bad in ((0,2), (True,0), (0,), "00"):
            with self.assertRaises(ValueError):
                delta((0,0),bad)
        with self.assertRaises(ValueError):
            audit((), True)
