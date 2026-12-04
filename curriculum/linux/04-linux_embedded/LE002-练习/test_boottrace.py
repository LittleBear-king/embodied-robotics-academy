import unittest
from boottrace import Event, elapsed, events
class Boundaries(unittest.TestCase):
    def test_capture(self): self.assertEqual(elapsed(*events[:2]),(107,110))
    def test_clocks(self): self.assertRaises(ValueError,elapsed,events[3],events[4])
    def test_resets(self): self.assertRaises(ValueError,elapsed,events[0],events[-1])
    def test_overlap(self): self.assertEqual(elapsed(Event("x","c",1,3,"a"),Event("x","c",2,5,"b")),(0,4))
    def test_reverse(self): self.assertRaises(ValueError,elapsed,events[1],events[0])
    def test_bad_interval(self): self.assertRaises(ValueError,elapsed,Event("x","c",2,1,"a"),Event("x","c",2,3,"b"))
if __name__=="__main__": unittest.main()
