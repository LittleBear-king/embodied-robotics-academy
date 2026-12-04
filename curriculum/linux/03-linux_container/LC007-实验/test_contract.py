import unittest
from contract import Observation,compare,verdict,effective_quota

class Tests(unittest.TestCase):
    def setUp(self):
        self.host=Observation('T1','baseline',{'kernel':'K4','root':'H','net':'A','asset':'v2'})
        self.app=Observation('T1','workload',{'kernel':'K4','root':'R','net':'A','asset':'v2'})
    def test_same_and_different(self):
        rows=compare(self.host,self.app,{'kernel':'same','root':'different','net':'same'})
        self.assertEqual(list(rows.values()),['meet','meet','meet'])
        self.assertEqual(verdict(rows),'accepted')
    def test_missing_is_not_match(self):
        rows=compare(self.host,self.app,{'network_policy':'same'})
        self.assertEqual(verdict(rows),'pending')
    def test_shared_network_violates_distinct_requirement(self):
        rows=compare(self.host,self.app,{'net':'different','limit':'same'})
        self.assertEqual(verdict(rows),'rejected')
    def test_different_batches(self):
        with self.assertRaises(ValueError):
            compare(self.host,Observation('T2','workload',{}),{'net':'same'})
    def test_misidentified_source(self):
        with self.assertRaises(ValueError):
            compare(self.host,self.host,{'kernel':'same'})
    def test_quota_composition(self):
        self.assertEqual(effective_quota(2,4),2)
        self.assertEqual(effective_quota(None,4),4)
        self.assertIsNone(effective_quota(None,None))
        with self.assertRaises(ValueError): effective_quota(0,None)
    def test_unknown_contract(self):
        with self.assertRaises(ValueError): compare(self.host,self.app,{'net':'maybe'})
        with self.assertRaises(ValueError): verdict({})

if __name__=='__main__': unittest.main()
