import unittest
from planes import Plane,fixture,crop,table
class Tests(unittest.TestCase):
    def setUp(self): self.y,self.uv=fixture()
    def test_distinct_stride_and_start(self):
        self.assertEqual((self.y.address(0,1),self.uv.address(0,1)),(7,9))
        self.assertEqual((self.y.read(0,1),self.uv.read(0,1)),(b'\x20',b'\x70\xb0'))
    def test_cell_not_byte(self):
        self.assertEqual(self.uv.address(1,1),11)
        self.assertEqual(self.uv.read(1,1),b'\x71\xb1')
    def test_view_retains_parent_strides(self):
        y,uv=crop(self.y,self.uv,2,2,2,2)
        self.assertEqual((y.base,uv.base,y.stride,uv.stride),(15,11,6,7))
        self.assertIs(y.raw,self.y.raw)
        self.assertEqual(y.read(1,1),b'\x43')
    def test_reject_misalignment(self):
        for args in [(1,0,2,2),(0,1,2,2),(2,2,4,2)]:
            with self.assertRaises(ValueError):crop(self.y,self.uv,*args)
    def test_check_row_and_length(self):
        for p in (Plane(b'123456',0,2,2,1,1),Plane(b'123456',0,2,2,1,5)):
            with self.assertRaises(ValueError):p.read(0,0)
    def test_last_row_no_tail_required(self):
        self.assertEqual(self.y.read(3,3),b'\x43')
        self.assertEqual(self.uv.read(1,1),b'\x71\xb1')
        with self.assertRaises(IndexError):self.y.read(4,2)
    def test_table(self):self.assertEqual(len(list(table())),26)
if __name__=='__main__':unittest.main()
