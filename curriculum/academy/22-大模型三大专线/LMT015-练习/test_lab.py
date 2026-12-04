import unittest
from lab import *
class Sweep(unittest.TestCase):
    def test_baseline(self):
        r=curve(DOCS,["1"],KEEP)[0]
        self.assertEqual((r["removed"],r["lines_removed"]),(["欢迎"],4))
    def test_sentinel(self):
        r=curve(DOCS,["1/2"],KEEP)[0]
        self.assertIn("须戴护具",r["flagged"]); self.assertNotIn("须戴护具",r["removed"])
        self.assertEqual(r["sentinel_kept"],2)
    def test_df_not_occurrence(self):
        self.assertNotIn("诊断甲",curve(DOCS,["1/2"])[0]["flagged"])
    def test_empty_not_zero(self):
        r=curve(DOCS,["1/4"])[0]
        self.assertEqual(r["empty"],4); self.assertIsNone(r["mean_pair_overlap"])
    def test_similarity_need_not_fall(self):
        # Stripping x from one of two docs increases pair score 1/3 -> 1/2.
        d={"a":["s","x"],"b":["s","y"],"other":["x"],"else":["x"],"third":["x"]}
        r=curve(d,["1","4/5"])
        self.assertEqual(r[0]["mean_pair_overlap"],"29/60")
        self.assertEqual(r[1]["mean_pair_overlap"],"1/14")
        # A particular pair can increase despite the global mean falling.
        self.assertEqual([x["pair_overlap"]["a"]["b"] for x in r],["1/3","1/2"])
    def test_monotone_mass(self):
        counts=[r["lines_removed"] for r in curve(DOCS,["1","3/4","1/2","1/4"],KEEP)]
        self.assertEqual(counts,sorted(counts))
if __name__=="__main__":unittest.main()
