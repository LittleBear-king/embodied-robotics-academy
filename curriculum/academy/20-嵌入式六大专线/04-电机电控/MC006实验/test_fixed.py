import unittest
from fixed import *
class Fixed(unittest.TestCase):
    s=Schema(F(1,256),8,'N m',-128)
    def test_exact(self):
        self.assertEqual(encode(F(3,8),'N m',self.s),96)
        self.assertEqual(decode(96,'N m',self.s),F(3,8))
    def test_half(self):
        self.assertEqual([encode(F(i,512),'N m',self.s) for i in (-1,1)],[-1,1])
    def test_round_trip(self):
        for k in range(-127,128):
            self.assertEqual(encode(decode(k,'N m',self.s),'N m',self.s),k)
    def test_reserved(self):
        with self.assertRaises(ValueError): decode(-128,'N m',self.s)
        with self.assertRaises(ValueError): encode(F(-1,2),'N m',self.s)
    def test_overflow(self):
        with self.assertRaises(ValueError): encode(F(1,2),'N m',self.s)
    def test_unit_and_type(self):
        with self.assertRaises(ValueError): encode(3,'A',self.s)
        with self.assertRaises(ValueError): decode(True,'N m',self.s)
if __name__=='__main__': unittest.main()
