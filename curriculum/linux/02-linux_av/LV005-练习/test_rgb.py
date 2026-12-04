import unittest
from rgb import PIXELS,ORDERS,build,read,roi_offset,table
class Tests(unittest.TestCase):
    def test_formats_and_stride(self):
        for order in ORDERS:
            for stride in (3*len(order),16):
                self.assertEqual(read(build(PIXELS,order,stride),3,2,order,stride),PIXELS)
    def test_hand_check_not_only_roundtrip(self):
        self.assertEqual(build(PIXELS,'RGB',16)[:3],bytes.fromhex('e7 11 09'))
        self.assertEqual(build(PIXELS,'BGR',16)[:3],bytes.fromhex('09 11 e7'))
        self.assertEqual(build(PIXELS,'BGRA',16)[16:20],bytes.fromhex('89 1f 07 ff'))
    def test_other_contract_swaps_roles(self):
        self.assertEqual(read(build(PIXELS,'BGR',16),3,2,'RGB',16)[0][0],(9,17,231))
    def test_padding_is_not_pixel(self):
        raw=build(PIXELS,'RGB',16)
        self.assertEqual(raw[9:16],bytes([0xcd])*7)
        self.assertEqual(read(raw,3,2,'RGB',16)[1][0],(7,31,137))
    def test_roi_retains_stride(self):
        self.assertEqual(roi_offset(2,1,3,2,3,16),22)
        with self.assertRaises(ValueError):roi_offset(3,1,3,2,3,16)
    def test_wrong_data_size(self):
        with self.assertRaises(ValueError):read(build(PIXELS,'RGB',16)[:-1],3,2,'RGB',16)
        with self.assertRaises(ValueError):read(b'',3,2,'RGB',8)
    def test_trace_rows(self):self.assertEqual(len(list(table())),25)
if __name__=='__main__': unittest.main()
