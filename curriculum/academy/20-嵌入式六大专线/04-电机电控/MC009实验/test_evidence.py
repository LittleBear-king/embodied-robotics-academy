import unittest
from evidence import *
class EvidenceGate(unittest.TestCase):
    def e(self,value=2,unit='ohm',kind='measurement',rev='v0',scenario='cold',source='A'):
        return Entry('R',value,unit,kind,rev,scenario,source)
    def q(self,*rows):
        return select(rows,'R','ohm','v0','cold','measurement')
    def test_measured(self): self.assertEqual(self.q(self.e()),('available',2,('A',)))
    def test_distinct_claims(self):
        self.assertEqual(self.q(self.e(kind='candidate'),self.e(kind='specification')),('missing',None,()))
    def test_scope(self): self.assertEqual(self.q(self.e(rev='v1'),self.e(scenario='hot'),self.e(unit='milliohm'))[0],'missing')
    def test_conflict(self): self.assertEqual(self.q(self.e(),self.e(3,source='B')),('review',None,('A','B')))
    def test_agreement(self): self.assertEqual(self.q(self.e(),self.e(source='B')),('available',2,('A','B')))
    def test_missing_source(self):
        with self.assertRaises(ValueError): self.q(self.e(source=''))
if __name__=='__main__': unittest.main()
