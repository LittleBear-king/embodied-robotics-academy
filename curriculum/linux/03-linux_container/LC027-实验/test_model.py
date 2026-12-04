from itertools import product
import unittest
from model import capacity, difference, rows

class CourseTests(unittest.TestCase):
    def test_receipts(self):
        data = list(rows())
        self.assertEqual(len(data), 24)
        for name, got, want in data:
            with self.subTest(name=name):
                self.assertEqual(got, want)

    def test_complete_chain_against_enumeration(self):
        for parent_cap, child_cap, child, siblings in product(range(5), repeat=4):
            result = capacity([(parent_cap, child+siblings), (child_cap, child)])
            feasible = [n for n in range(1, 6) if child + n <= child_cap
                        and child + siblings + n <= parent_cap]
            self.assertEqual(result[-1] == "FITS_MODEL", 1 in feasible)
            self.assertEqual(max(0, result[-2]), max(feasible, default=0))

    def test_gauge_nonidentifiability(self):
        ident = dict(boot="p", group="g", generation="e", scope="v")
        for path in [(3,3,3), (3,5,3), (3,1,3)]:
            a = {**ident,"t":0,"current":path[0]}
            b = {**ident,"t":2,"current":path[-1]}
            self.assertEqual(difference(a,b,"current"), ["NET",0])
        for bad in [[[False,1]], [[1,False]], [], [[-3,0]]]:
            with self.assertRaises(ValueError):
                capacity(bad)
