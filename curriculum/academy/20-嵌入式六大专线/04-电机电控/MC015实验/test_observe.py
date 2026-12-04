import unittest
from observe import *
class Observe(unittest.TestCase):
    s=Segment(0,5,frozenset({'low','inline'})),Segment(5,10,frozenset({'high','inline'}))
    def test_low(self): self.assertEqual(review(self.s,'low',(1,4),1),'observable')
    def test_high(self): self.assertEqual(review(self.s,'high',(6,8),1),'observable')
    def test_mismatch(self): self.assertEqual(review(self.s,'low',(6,8),1),'not-certified')
    def test_crossing(self): self.assertEqual(review(self.s,'inline',(4,6),0),'not-certified')
    def test_guard(self): self.assertEqual(review(self.s,'high',(5,8),1),'not-certified')
    def test_invalid(self):
        with self.assertRaises(ValueError): review(self.s,'inline',(3,3),0)
if __name__=='__main__': unittest.main()
