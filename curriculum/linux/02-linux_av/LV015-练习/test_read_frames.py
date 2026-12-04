import unittest
from read_frames import Capture,Reply,decode,table

class Tests(unittest.TestCase):
    def test_one_frame_two_signed_samples(self):
        c=Capture(2,3);c.supply([(11,-31),(13,-37)])
        r=c.read(1)
        self.assertEqual((r.status,r.returned,r.payload),('ok',1,bytes.fromhex('0b 00 e1 ff')))
        self.assertEqual(decode(r,2),[(11,-31)])
        self.assertEqual(len(c.q),1)
    def test_short_is_not_xrun(self):
        c=Capture(2,3);c.supply([(1,-3)])
        r=c.read(3)
        self.assertEqual((r.status,r.returned,len(r.payload)),('short',1,4))
        self.assertFalse(c.xrun)
    def test_empty_wait(self):
        c=Capture(2,3)
        self.assertEqual(c.read(1),Reply('again',0,b''))
        c.supply([(1,-1)])
        self.assertEqual(c.read(1).status,'ok')
    def test_overrun_separate_and_no_payload(self):
        c=Capture(2,3)
        self.assertEqual(c.supply([(1,-1)]*4),3)
        self.assertEqual(c.read(1),Reply('xrun',0,b''))
    def test_three_channels_signed_boundaries(self):
        c=Capture(3,3);c.supply([(-32768,32767,-1)])
        self.assertEqual(decode(c.read(1),3),[(-32768,32767,-1)])
    def test_reject_shape_and_wrong_return_count(self):
        c=Capture(2,3)
        with self.assertRaises(ValueError):c.supply([(1,)])
        with self.assertRaises(ValueError):decode(Reply('ok',2,b'\x00'*4),2)
    def test_trace(self):self.assertEqual(len(list(table())),7)
if __name__=='__main__':unittest.main()
