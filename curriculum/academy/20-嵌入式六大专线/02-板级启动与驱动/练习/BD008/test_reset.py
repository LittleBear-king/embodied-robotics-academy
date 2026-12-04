import unittest
from reset import Event,attribute
class Reset(unittest.TestCase):
    P={'supply':0,'pin':1,'debug':1,'watchdog':2}
    def r(self,rows): return attribute([Event(*r) for r in rows],2,'main',self.P)
    def test_possible_blocks_lower_priority(self):
        self.assertEqual(self.r([('supply','possible',2,'main'),('watchdog','confirmed',2,'main')]),('undetermined',('supply',)))
    def test_stale(self):
        self.assertEqual(self.r([('supply','stale',2,'main'),('watchdog','confirmed',2,'main')]),('primary-in-policy',('watchdog',)))
    def test_domains(self):
        self.assertEqual(self.r([('pin','confirmed',2,'aux'),('supply','confirmed',1,'main')]),('unattributed',()))
    def test_tie(self):
        self.assertEqual(self.r([('pin','confirmed',2,'main'),('debug','confirmed',2,'main')]),('undetermined',('debug','pin')))
    def test_duplicate(self):
        self.assertEqual(self.r([('pin','confirmed',2,'main'),('pin','possible',2,'main')]),('primary-in-policy',('pin',)))
    def test_invalid(self):
        with self.assertRaises(ValueError): self.r([('unknown','confirmed',2,'main')])
if __name__=='__main__': unittest.main()
