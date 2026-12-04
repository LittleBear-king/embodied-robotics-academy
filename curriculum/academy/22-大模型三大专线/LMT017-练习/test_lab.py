import unittest
from lab import *
class Temperature(unittest.TestCase):
    def test_as_is(self):
        x=plan(CLEAN,1,1000)
        self.assertEqual(x["rare"]["weight"],.019)
        self.assertAlmostEqual(x["rare"]["effective_repeat"],1)
    def test_share_shifts(self):
        base,hot=plan(CLEAN,1,1000),plan(CLEAN,2,1000)
        self.assertGreater(hot["rare"]["weight"],base["rare"]["weight"])
        self.assertLess(hot["zh"]["weight"],base["zh"]["weight"])
    def test_sums(self):
        self.assertAlmostEqual(sum(v["expected_draws"] for v in plan(CLEAN,2,1000).values()),1000)
    def test_only_one(self):
        x=plan({"a":1,"b":0},3,100)
        self.assertEqual(x["a"]["expected_unique"],1)
        self.assertEqual(x["a"]["effective_repeat"],100)
        self.assertIsNone(x["b"]["effective_repeat"])
    def test_with_replacement(self):
        x=plan({"a":2},1,2)["a"]
        self.assertEqual(x["effective_repeat"],1)
        self.assertEqual(x["expected_unique"],1.5)
    def test_no_candidates(self):
        with self.assertRaises(ValueError):plan({"a":0},2,10)
    def test_identifier_order(self):
        self.assertEqual(plan(CLEAN,2,1000),plan(dict(reversed(list(CLEAN.items()))),2,1000))
if __name__=="__main__":unittest.main()
