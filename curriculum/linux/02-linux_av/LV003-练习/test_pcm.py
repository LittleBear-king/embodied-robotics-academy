import unittest
from pcm import unpack,interleaved,sign_extend,table
class Tests(unittest.TestCase):
    def test_endian(self):
        self.assertEqual(unpack(bytes.fromhex('01 00'),2,'little',True),[1])
        self.assertEqual(unpack(bytes.fromhex('01 00'),2,'big',True),[256])
    def test_signedness(self):
        self.assertEqual(unpack(b'\xff\xff',2,'little',True),[-1])
        self.assertEqual(unpack(b'\xff\xff',2,'little',False),[65535])
    def test_u8_midpoint(self):
        self.assertEqual([x-128 for x in unpack(b'\x00\x80\xff',1,'little',False)],[-128,0,127])
    def test_packed_24(self):
        self.assertEqual(unpack(bytes.fromhex('00 00 80 ff ff ff ff ff 7f'),3,'little',True),
                         [-8388608,-1,8388607])
    def test_sign_extend_agrees(self):
        self.assertEqual([sign_extend(x,24) for x in (0,0x7fffff,0x800000,0xffffff)],
                         [0,8388607,-8388608,-1])
    def test_channels(self):
        data=bytes.fromhex('01 00 ff ff 02 00 fe ff')
        self.assertEqual(interleaved(data,2,2,'little',True),[(1,-1),(2,-2)])
    def test_bad_boundaries(self):
        with self.assertRaises(ValueError):unpack(b'\x00',2,'little',True)
        with self.assertRaises(ValueError):interleaved(b'\x00\x00',2,2,'little',True)
    def test_trace_rows(self):self.assertEqual(len(list(table())),61)
if __name__=='__main__':unittest.main()
