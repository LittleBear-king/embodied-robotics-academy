import unittest
from lab import *
class MixFreeze(unittest.TestCase):
    def setUp(self):self.m=freeze(DATA,EXCLUDE,{"a":2,"b":1},2,"paper")
    def test_selected(self):
        self.assertEqual(set(self.m["ordered_ids"])&set(EXCLUDE),set())
        self.assertEqual([len(x) for x in self.m["shard_ids"]],[2,1])
    def test_order(self):
        self.assertTrue(replay(self.m,dict(reversed(list(DATA.items()))),EXCLUDE))
    def test_drift_input(self):
        self.assertFalse(replay(self.m,dict(DATA,A1=("a","替换")),EXCLUDE))
    def test_changed_exclusion(self):
        self.assertFalse(replay(self.m,DATA,dict(EXCLUDE,C1="new-reason")))
    def test_quota_gap(self):
        with self.assertRaises(ValueError): freeze(DATA,EXCLUDE,{"a":3},2,"paper")
    def test_unknown_exclusion(self):
        with self.assertRaises(ValueError): freeze(DATA,dict(EXCLUDE,Z="missing"),{},2,"paper")
    def test_shard_tamper(self):
        m=dict(self.m,shard_ids=self.m["shard_ids"][::-1])
        self.assertFalse(replay(m,DATA,EXCLUDE))
if __name__=="__main__":unittest.main()
