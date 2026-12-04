import itertools
import unittest
from layout_model import layout, encode, decode

def occupancy(fields):
    """Independent oracle: slide using a periodic sequence of allowed positions."""
    tiles = []
    starts = {}
    for name, width, modulus in fields:
        allowed = itertools.count(0, modulus)
        start = next(x for x in allowed if x >= len(tiles))
        tiles.extend([None] * (start - len(tiles)))
        starts[name] = start
        tiles.extend([name] * width)
    first = next(x for x in range(1, 9) if all(x % a == 0 for _, _, a in fields))
    while not all(len(tiles) % a == 0 for _, _, a in fields):
        tiles.append(None)
    return tuple(tiles), first, starts

class Review(unittest.TestCase):
    def test_named_variants(self):
        a = (("kind",1,1),("serial",4,4),("flag",2,2))
        b = (("kind",1,1),("serial",4,2),("flag",2,2))
        c = a[1:] + a[:1]
        self.assertEqual(layout(a), ((("kind",0,1),("serial",4,8),("flag",8,10)),4,12))
        self.assertEqual(layout(b), ((("kind",0,1),("serial",2,6),("flag",6,8)),2,8))
        self.assertEqual(layout(c), ((("serial",0,4),("flag",4,6),("kind",6,7)),4,8))

    def test_grid(self):
        variants = [(w, a) for w in (1,2,4,8) for a in (1,2,4,8) if w % a == 0]
        checked = 0
        for spec in itertools.product(variants, repeat=3):
            fields = tuple((name, *pair) for name, pair in zip("abc", spec))
            for order in itertools.permutations(fields):
                expected, alignment, starts = occupancy(order)
                actual, got_alignment, stride = layout(order)
                self.assertEqual((got_alignment, stride), (alignment, len(expected)))
                board = [None] * stride
                for name, start, stop in actual:
                    self.assertEqual(start, starts[name])
                    for i in range(start, stop):
                        self.assertIsNone(board[i])
                        board[i] = name
                self.assertEqual(tuple(board), expected)
                checked += 1
        self.assertEqual(checked, 6000)

    def test_codec_gold(self):
        gold = bytes.fromhex("0a 01 02 03 04 05 06")
        self.assertEqual(encode(10, 0x01020304, 0x0506), gold)
        self.assertEqual(decode(gold), (10, 16909060, 1286))
        self.assertEqual(decode(bytes.fromhex("0a 04 03 02 01 06 05")), (10, 67305985, 1541))
        for category, number, flag in itertools.product(
                (0, 10, 255), (0, 66051, 0xFFFFFFFF), (0, 0x0506, 65535)):
            self.assertEqual(decode(encode(category, number, flag)), (category, number, flag))

    def test_invalid(self):
        for bad in ((), (("x", 2, 4),), (("x", 2, 3),), (("x", 1, True),),
                    (("x", 1, 1), ("x", 2, 1))):
            with self.assertRaises(ValueError):
                layout(bad)
        for row in ((False, 1, 1), (-1, 1, 1), (256, 0, 0), (1, 2**32, 1), (1, 1, 2**16)):
            with self.assertRaises(ValueError):
                encode(*row)
        for bad in (b"A"*6, b"A"*8, bytearray(7)):
            with self.assertRaises(ValueError):
                decode(bad)

if __name__ == "__main__":
    unittest.main()
