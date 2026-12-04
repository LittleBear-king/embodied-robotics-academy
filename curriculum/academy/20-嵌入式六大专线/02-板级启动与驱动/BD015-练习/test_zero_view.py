from itertools import product
import unittest
from zero_view import View, review

def make(mode="warm",baseline="trusted",before=None,after=None):
    return View(mode,baseline,
                (7,5,6,8,9,2) if before is None else before,
                (7,0,0,8,9,2) if after is None else after)

class Paper(unittest.TestCase):
    def test_gates(self):
        for mode,trust,old,new,ret in product(("cold","warm"),("trusted","unknown"),
                    (0,1),(0,1),(2,3)):
            data=make(mode,trust,(7,old,0,8,9,2),(7,new,0,8,9,ret))
            zeros = "nonzero" if new else "clear-witness" if old else "zero-seen"
            retained = ("unknown" if mode!="warm" or trust!="trusted" else
                        "same" if ret==2 else "changed")
            self.assertEqual(review(data),(zeros,"same",retained))

    def test_neighbor_is_independent(self):
        self.assertEqual(review(make(after=(0,0,0,8,9,2))),
                         ("clear-witness","changed","same"))
        self.assertEqual(review(make(mode="cold",after=(7,0,0,8,9,3))),
                         ("clear-witness","same","unknown"))

    def test_two_zero_bytes_and_both_neighbors(self):
        self.assertEqual(review(make(after=(7,0,1,6,9,2))),
                         ("nonzero","changed","same"))
        self.assertEqual(review(make(before=(7,0,0,8,9,2))),
                         ("zero-seen","same","same"))
        self.assertEqual(review(make(before=(7,0,1,8,9,2))),
                         ("clear-witness","same","same"))

    def test_invalid(self):
        for row in (make(mode="other"),make(baseline="none"),
                    make(after=(7,0)),make(after=(7,True,0,8,9,2)),
                    make(after=(7,0,0,8,9,256)),make(after=[7,0,0,8,9,2])):
            with self.assertRaises(ValueError):
                review(row)
