from unittest import TestCase,main
from frames import *
class Cases(TestCase):
    def test_origin(self): self.assertEqual(fixture().convert((0,0,0),"camera","room"),(570,900,520))
    def test_point(self): self.assertEqual(fixture().convert((20,-10,300),"camera","room"),(590,1200,530))
    def test_probe(self): self.assertEqual(fixture().convert((20,-10,300),"camera","probe"),(450,-30,-60))
    def test_axis(self):
        t=fixture()
        self.assertEqual([t.convert(p,"camera","room") for p in I],[(571,900,520),(570,900,519),(570,901,520)])
    def test_round_trip(self):
        t=fixture()
        for a in ("room","body","camera","probe"):
            for b in ("room","body","camera","probe"):
                self.assertEqual(t.convert(t.convert((19,23,-41),a,b),b,a),(19,23,-41))
    def test_invalid_basis(self):
        for axes in (((1,0,0),(0,1,0),(0,0,-1)),((1,0,0),(1,0,0),(0,0,1))):
            with self.assertRaises(ValueError): Pose((0,0,0),axes)
    def test_bad_tree(self):
        p=Pose((0,0,0),I)
        for rows in ({"a":("b",p)},{"a":("b",p),"b":("a",p)},{"room":("room",p)}):
            with self.assertRaises(ValueError): Tree(rows)
    def test_bool(self):
        with self.assertRaises(ValueError): fixture().convert((True,0,0),"camera","room")
if __name__=="__main__": main()
