from itertools import permutations, product
import unittest
from fixture import Cell, inspect, paper

class Fixture(unittest.TestCase):
    def test_same_alarm_different_reason(self):
        self.assertEqual(inspect(paper(8,11,3)), (3, ("path-only","subject")))
        self.assertEqual(inspect(paper(8,11,0)), (0, ("inside","subject")))
        self.assertEqual(inspect(paper(7,9,-3)), (-3, ("path-only","inside")))

    def test_exhaustive_injected_values(self):
        for a,b,d in product(range(4,12),range(4,12),range(-3,4)):
            out = inspect(paper(a,b,d))
            flags = []
            for x in (a,b):
                if x not in range(5,11):
                    flags.append("subject")
                elif x+d not in range(5,11):
                    flags.append("path-only")
                else:
                    flags.append("inside")
            self.assertEqual(out,(d,tuple(flags)))

    def test_reordering(self):
        for cells in permutations(paper(8,11,3)):
            self.assertEqual(inspect(cells),(3,("path-only","subject")))

    def test_unknown_and_no_unjustified_fit(self):
        rows = paper(8,11,3)
        self.assertEqual(inspect(rows[:-1]),"missing")
        self.assertEqual(inspect((*rows[:-1], Cell("B","F",15))),"nonadditive")
        self.assertEqual(inspect((*rows,rows[0])),"invalid")
        self.assertEqual(inspect((*rows[:-1], Cell("B","F",True))),"invalid")
