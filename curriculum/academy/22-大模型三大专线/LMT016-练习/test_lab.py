import unittest
from lab import *
class QualityAudit(unittest.TestCase):
    def test_composition_and_retention(self):
        r=audit(ROWS,6); self.assertEqual(r["totals"],[18,12])
        self.assertEqual(r["groups"]["zh"]["retention"],"7/8")
        self.assertEqual(r["groups"]["other"]["retention"],"1/4")
        self.assertEqual(r["groups"]["zh"]["share_before"],"4/9")
        self.assertEqual(r["groups"]["zh"]["share_after"],"7/12")
    def test_mixed_unknown(self):
        r=audit(ROWS,6)["groups"]
        self.assertEqual((r["unknown"]["after"],r["mixed"]["after"]),(1,0))
    def test_empty_denominator(self):
        self.assertIsNone(audit(ROWS,10)["groups"]["zh"]["share_after"])
        self.assertIsNone(wilson(0,0))
    def test_finite_bounds(self):
        self.assertEqual(wilson(0,4),[0.0,0.489891])
        self.assertEqual(wilson(4,4),[0.510109,1.0])
    def test_group_strata(self):
        r=audit(ROWS,6)["strata"]
        self.assertEqual(r["short/other"],[4,1])
        self.assertNotIn("report/other",r)
    def test_reversal_not_an_error(self):
        r=audit([("a",8,"x"),("a",0,"x"),("b",0,"x"),("b",0,"x")],7)["groups"]
        self.assertEqual((r["a"]["retention"],r["a"]["share_after"]),("1/2","1"))
    def test_order(self):
        self.assertEqual(audit(ROWS,6),audit(ROWS[::-1],6))
if __name__=="__main__":unittest.main()
