import unittest
from lab import *
class Tokens(unittest.TestCase):
    def test_roundtrip(self):
        for t in ("A鸭🦆","e\u0301","é","\r\n",""):
            for g in range(1,8): self.assertEqual(b"".join(encode(t,g)).decode(),t)
    def test_mixed_units(self):
        a,b=report("A鸭🦆",1),report("A鸭🦆",3)
        self.assertEqual((a["bytes"],a["tokens"],b["tokens"]),(8,8,3))
        self.assertEqual((a["bits_per_token"],b["bits_per_token"]),("8","64/3"))
        self.assertEqual(a["bits_per_byte"],b["bits_per_byte"])
    def test_unicode_canonical_forms_different_bytes(self):
        self.assertEqual((report("é",1)["bytes"],report("e\u0301",1)["bytes"]),(2,3))
    def test_empty(self):
        self.assertIsNone(report("",3)["bits_per_byte"])
        self.assertIsNone(aggregate([report("",1)],"tokens"))
    def test_aggregation(self):
        s=[report("AAAA",3),report("A",3)]
        self.assertEqual(aggregate(s,"tokens"),F(40,3))
        self.assertNotEqual(aggregate(s,"tokens"),(F(16)+F(8))/2)
    def test_gradual(self):
        for g in (1,2,3,8): self.assertEqual(report("小鸭🦆",g)["bits_per_byte"],"8")
if __name__=="__main__":unittest.main()
