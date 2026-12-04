import unittest
from align import *
class Align(unittest.TestCase):
    s=Observation(4,9,'A',True)
    normal=Observation(4,9,'A',False)
    def test_partial(self): self.assertEqual(compare(3,8,'A',[self.s],False),'unaligned')
    def test_epoch(self): self.assertEqual(compare(4,9,'B',[self.s],False),'unaligned')
    def test_both(self): self.assertEqual(compare(4,9,'A',[self.s],False),'both-candidates')
    def test_independent(self):
        self.assertEqual(compare(5,8,'A',[self.s],True),'voltage-candidate')
        self.assertEqual(compare(5,8,'A',[self.normal],False),'current-candidate')
    def test_conflict(self): self.assertEqual(compare(5,8,'A',[self.s,self.normal],True),'conflict')
    def test_neither(self): self.assertEqual(compare(5,8,'A',[self.normal],True),'neither-in-model')
if __name__=='__main__': unittest.main()
