import unittest
from frames import Transform,fixture
class TestFrames(unittest.TestCase):
    def close(self,a,b):
        for x,y in zip(a,b): self.assertAlmostEqual(x,y)
    def test_origins(self):
        a,b=fixture()
        self.close(a.point((0,0,0)),(100,50,8))
        self.close(a.then_child(b).point((0,0,0)),(90,80,40))
    def test_target(self):
        a,b=fixture()
        self.close(a.then_child(b).inverse().point((90,100,12)),(20,0,-28))
    def test_reverse(self):
        a,b=fixture()
        with self.assertRaises(ValueError): b.then_child(a)
    def test_round_trip(self):
        a,b=fixture();c=a.then_child(b)
        for p in [(0,0,0),(-76,18,-6),(7,31,9)]:
            self.close(c.inverse().point(c.point(p)),p)
    def test_direction_no_translation(self):
        a,b=fixture()
        self.close(a.then_child(b).inverse().rotate((1,0,0)),(0,-1,0))
    def test_disconnected(self):
        a,_=fixture()
        with self.assertRaises(ValueError):a.then_child(Transform('floor','bin',0,(0,0,0)))
    def test_bad_input(self):
        with self.assertRaises(ValueError):Transform('table','plate',0,(0,0,float('inf')))
