import unittest
from reachable import *
class Reachable(unittest.TestCase):
    def test_reachable(self): self.assertEqual(assess(2,1,2,3,6)['reasons'],())
    def test_voltage_only(self): self.assertEqual(assess(2,1,5,3,6)['reasons'],('voltage',))
    def test_current_only(self): self.assertEqual(assess(F(7,2),1,2,3,6)['reasons'],('current',))
    def test_both(self): self.assertEqual(assess(4,1,5,3,6)['reasons'],('current','voltage'))
    def test_boundary_sign_and_empty(self):
        self.assertEqual(assess(-1,1,-5,3,6)['range'],(-1,3))
        self.assertEqual(assess(-1,1,-5,3,6)['reasons'],())
        self.assertIsNone(assess(0,1,10,3,6)['range'])
    def test_invalid(self):
        with self.assertRaises(ValueError): assess(2,0,2,3,6)
if __name__=='__main__': unittest.main()
