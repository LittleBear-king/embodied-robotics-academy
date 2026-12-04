import unittest
from lab import *
class NearDuplicate(unittest.TestCase):
    def test_exact_scores(self):
        self.assertEqual(cluster(DEMO,"3/4")["pairs"],[["A","B","3/4"],["A","C","1/2"],["B","C","3/4"]])
    def test_threshold_flip(self):
        self.assertEqual(cluster(DEMO,"3/4")["groups"],[["A","B","C"]])
        self.assertEqual(cluster(DEMO,"4/5")["groups"],[["A"],["B"],["C"]])
    def test_transitive_chaining(self):
        self.assertNotIn(["A","C"],cluster(DEMO,"3/4")["edges"])
    def test_short_no_launder(self):
        self.assertEqual(cluster({"a":"字","b":"另"},"1/2")["pairs"],[["a","b",None]])
    def test_unicode_and_whitespace(self):
        self.assertEqual(shingles("e\u0301 鸭"),shingles("é鸭"))
    def test_bad_threshold(self):
        with self.assertRaises(ValueError): cluster(DEMO,0)
    def test_order_invariance(self):
        self.assertEqual(cluster(DEMO,"3/4"),cluster(dict(reversed(list(DEMO.items()))),"3/4"))
if __name__=="__main__": unittest.main()
