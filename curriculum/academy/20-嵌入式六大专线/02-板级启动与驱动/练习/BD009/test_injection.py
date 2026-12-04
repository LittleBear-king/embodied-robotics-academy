import unittest
from fractions import Fraction as F
from injection import screen
class Injection(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(screen((3000,3300),(250,500),(10000,12000),F(1,4),True),
                         ('cannot-exclude-exceeding',(F(5,24),F(61,200))))
    def test_above(self):
        self.assertEqual(screen((3000,3300),(250,500),(10000,12000),F(1,8),True)[0],'exceeds')
    def test_exact_limit(self):
        self.assertEqual(screen((0,10),(0,0),(10,10),1,True)[0],'within-assumed-limit')
    def test_unknown(self):
        self.assertEqual(screen(None,None,None,None,True),('missing-evidence',None))
        self.assertEqual(screen(None,None,None,None,None),('unknown-domain',None))
    def test_negative_delta(self):
        self.assertEqual(screen((0,1),(2,3),(5,6),0,True)[1],(0,0))
    def test_invalid(self):
        with self.assertRaises(ValueError): screen((1,2),(0,0),(0,4),1,True)
if __name__=='__main__': unittest.main()
