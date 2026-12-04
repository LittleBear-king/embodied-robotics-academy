from itertools import product
import unittest
from gate import Receipt, assess

def r(metric, low=4, high=6, **change):
    props = dict(unit="D01", config="x", rule="paper-1",
                 metric=metric, low=low, high=high)
    return Receipt(**(props | change))

class Freeze(unittest.TestCase):
    def test_combine(self):
        cases = (None, (5, 6), (9, 10), (7, 9))
        mapping = (
            ("hold", "hold", "reject", "hold"),
            ("hold", "review", "reject", "hold"),
            ("reject", "reject", "reject", "reject"),
            ("hold", "hold", "reject", "hold"),
        )
        for i,j in product(range(4), repeat=2):
            receipts = [r(m, *cases[k]) for m,k in (("a",i),("b",j))
                        if cases[k] is not None]
            self.assertEqual(assess("D01","x",receipts), mapping[i][j])

    def test_grid_by_enumerating_values(self):
        target = {2,3,4,5,6,7,8}
        for lo,hi in product(range(11), repeat=2):
            if lo > hi:
                want = "invalid"
            else:
                possible = set(range(lo,hi+1))
                want = ("review" if possible <= target else
                        "reject" if possible.isdisjoint(target) else "hold")
            self.assertEqual(assess("D01","x",[r("a",lo,hi),r("b")]),want)

    def test_revisions_and_duplicates(self):
        OK = [r("a"),r("b")]
        self.assertEqual(assess("D01","x",OK*2),"review")
        self.assertEqual(assess("D01","x",[r("a",rule="paper-2"),r("b")]),"hold")
        self.assertEqual(assess("D01","x",[r("a",unit="D02"),r("b")]),"hold")
        self.assertEqual(assess("D01","x",[r("a",config="y"),r("b")]),"hold")
        self.assertEqual(assess("D01","x",[r("a",3,9),*OK]),"invalid")
        self.assertEqual(assess("D01","x",[r("future"),*OK]),"invalid")

    def test_no_implicit_alternate_config(self):
        self.assertEqual(assess("D01","y",[r("a",config="y"),r("b",config="y")]),
                         "invalid")
