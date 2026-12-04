import unittest
from signs import *
class SignTests(unittest.TestCase):
    def test_cycle(self): self.assertEqual(parity(('b','c','a')),1)
    def test_reflection(self): self.assertEqual(parity(('a','c','b')),-1)
    def test_power_both(self):
        r=report(Frame(('a','c','b'),-1,-1),2,.5)
        self.assertEqual((r['mapped'],r['power'],r['same_axis_sign']),((-2,-.5),1,True))
    def test_only_one(self):
        r=report(Frame(('a','b','c'),-1,1),2,.5)
        self.assertEqual((r['power'],r['same_axis_sign']),(-1,False))
    def test_zero(self):
        self.assertFalse(report(Frame(('a','b','c'),1,-1),0,1)['same_axis_sign'])
    def test_bad_names(self):
        with self.assertRaises(ValueError): parity(('a','b','a'))
if __name__=='__main__': unittest.main()
