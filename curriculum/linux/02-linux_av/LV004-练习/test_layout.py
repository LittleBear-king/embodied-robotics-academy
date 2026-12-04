import unittest
from layout import layout,deinterleave,Join,remap,table
class Tests(unittest.TestCase):
    def test_two_layouts(self):
        f=[(11,-31),(13,-37),(17,-43)]
        self.assertEqual([i[3] for i in layout(f,('L','R'))],[11,-31,13,-37,17,-43])
        self.assertEqual([i[3] for i in layout(f,('L','R'),True)],[11,13,17,-31,-37,-43])
    def test_three_channels(self):
        self.assertEqual(deinterleave([11,22,33,14,25,36],3),[[11,14],[22,25],[33,36]])
    def test_role_remap(self):
        self.assertEqual(remap([(11,-31,27)],['L','R','M'],['M','L','R']),[(27,11,-31)])
        with self.assertRaises(ValueError):remap([(11,-31)],['L','R'],['R','R'])
    def test_every_split(self):
        raw=bytes.fromhex('0b 00 e1 ff 0d 00 db ff 11 00 d5 ff')
        for split in range(len(raw)+1):
            j=Join(4)
            self.assertEqual(j.feed(raw[:split])+j.feed(raw[split:]),raw)
            j.close()
    def test_truncated(self):
        j=Join(4)
        self.assertEqual(j.feed(b'abcde'),b'abcd')
        with self.assertRaises(ValueError):j.close()
        with self.assertRaises(ValueError):j.feed(b'fgh')
    def test_bad_frame(self):
        with self.assertRaises(ValueError):layout([(1,)],('L','R'))
        with self.assertRaises(ValueError):deinterleave([1,2,3],2)
    def test_time_not_serialized_order(self):
        samples=list(table())[1:]
        self.assertEqual([i[4] for i in samples[:6]],[0,0,125,125,250,250])
        self.assertEqual([i[4] for i in samples[6:]],[0,125,250,0,125,250])
if __name__=='__main__':unittest.main()
