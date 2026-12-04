import unittest
from lab import *
class Splits(unittest.TestCase):
    def test_sources_pass_clusters_fail(self):
        self.assertEqual(audit(ROWS)["conflicts"],{"source":[],"cluster":["near2"]})
    def test_transitive_component(self):
        self.assertIn(dict(docs=["a","b","c","d"],train=2,holdout=2),
                      audit(ROWS)["components"])
    def test_reassign_together(self):
        fixed=tuple((d,s,c,"holdout" if d in "abcd" else side) for d,s,c,side in ROWS)
        self.assertEqual(audit(fixed)["conflicts"],{"source":[],"cluster":[]})
    def test_reverse_invariance(self):
        self.assertEqual(audit(ROWS),audit(ROWS[::-1]))
    def test_unknown_not_shared(self):
        r=audit([("n","","","train"),("m","","","holdout")])
        self.assertEqual(r["unknown"],["m","n"]); self.assertEqual(len(r["components"]),2)
    def test_namespace(self):
        r=audit([("n","same","p","train"),("m","s","same","holdout")])
        self.assertEqual(len(r["components"]),2)
    def test_reject_double_assignment(self):
        with self.assertRaises(ValueError): audit(ROWS+(ROWS[0],))
if __name__=="__main__":unittest.main()
