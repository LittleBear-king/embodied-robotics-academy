import unittest
from dataclasses import replace
from checkpoint import Claim,Event,assess,gate
class Tests(unittest.TestCase):
    def setUp(self):
        self.c=Claim('reader','open','asset','v2','reader')
        self.e=Event('A','reader','open','asset','v2','reader')
    def result(self,*events):
        rows=assess('A',[self.c],events)
        return next(iter(rows.values())),gate(rows)
    def test_observation(self):self.assertEqual(self.result(self.e),('pass','accept'))
    def test_repeat_is_not_conflict(self):self.assertEqual(self.result(self.e,self.e),('pass','accept'))
    def test_wrong_actor(self):self.assertEqual(self.result(replace(self.e,subject='host')),('unknown','pending'))
    def test_wrong_phase(self):self.assertEqual(self.result(replace(self.e,phase='release')),('unknown','pending'))
    def test_wrong_source(self):self.assertEqual(self.result(replace(self.e,source='manifest')),('unknown','pending'))
    def test_wrong_run(self):self.assertEqual(self.result(replace(self.e,run='B')),('unknown','pending'))
    def test_actual_mismatch(self):self.assertEqual(self.result(replace(self.e,value='v1')),('fail','reject'))
    def test_contradiction_is_not_last_writer_wins(self):
        self.assertEqual(self.result(self.e,replace(self.e,value='v1')),('conflict','pending'))
    def test_empty_or_duplicate(self):
        with self.assertRaises(ValueError): gate({})
        with self.assertRaises(ValueError): assess('A',[self.c,self.c],[self.e])
if __name__=='__main__': unittest.main()
