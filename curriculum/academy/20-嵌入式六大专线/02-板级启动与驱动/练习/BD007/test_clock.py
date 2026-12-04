import unittest
from fractions import Fraction
from clock import CRYSTAL,BYPASS,resolve

class Clock(unittest.TestCase):
    def test_distinct_modes(self):
        self.assertEqual(resolve(CRYSTAL,'bus',{'xtal-ready'}), 4000000)
        self.assertEqual(resolve(BYPASS,'bus',{'external-ready'}),6000000)
    def test_wrong_evidence(self):
        self.assertIsNone(resolve(CRYSTAL,'bus',{'external-ready'}))
    def test_missing_parent(self):
        self.assertIsNone(resolve({'a':('divide','missing',1)},'a',set()))
    def test_cycle(self):
        with self.assertRaises(ValueError): resolve({'a':('divide','b',2),'b':('divide','a',1)},'a',set())
    def test_exact_arithmetic(self):
        self.assertEqual(resolve({'s':('source',2,'ok'),'b':('divide','s',3)},'b',{'ok'}),Fraction(2,3))
    def test_invalid(self):
        with self.assertRaises(ValueError): resolve({'b':('divide','s',0)},'b',set())
if __name__=='__main__': unittest.main()
