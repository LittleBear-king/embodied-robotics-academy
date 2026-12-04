import unittest
from fractions import Fraction as F
from speed import fixed, reciprocal

class TestSpeed(unittest.TestCase):
    def test_windows_and_staleness(self):
        edges = tuple((t, 1) for t in (0, 8, 16, 24))
        self.assertEqual([fixed(edges, a, a + 4, True) for a in range(0,24,4)],
                         [F(0), F(1,4)] * 3)
        self.assertEqual(fixed(edges, 1, 7, None), None)
        self.assertEqual(reciprocal(edges, 24, 1, 8, True), (F(1,8), 0, (16,24)))
        self.assertEqual(reciprocal(edges, 32, 1, 8, True), (F(1,8), 8, (16,24)))
        self.assertEqual(reciprocal(edges, 33, 1, 8, True), (None, 9, (16,24)))

    def test_reverse_gap_and_initial(self):
        edges = ((1,-1),(4,-1),(5,1))
        self.assertEqual(reciprocal(edges,4,1,4,True), (F(-1,3),0,(1,4)))
        self.assertEqual(reciprocal(edges,5,1,4,True), (None,0,(4,5)))
        self.assertEqual(reciprocal(edges,5,2,4,True), (None,0,(1,5)))
        self.assertEqual(reciprocal(edges,5,1,4,False), (None,0,(4,5)))
        self.assertEqual(reciprocal(edges,1,1,4,True), (None,None,None))
        self.assertEqual(fixed(edges,1,5,True), F(0))

    def test_independent_rational_grid(self):
        count = 0
        for period in range(2,9):
            for phase in range(period):
                for width in range(1,10):
                    for sign in (-1,1):
                        edges = tuple((n,sign) for n in range(31) if (n-phase)%period == 0)
                        for begin in range(5):
                            end = begin + width
                            # Difference of exact unfolded spatial quantizations, not an edge-list filter.
                            expected = F(sign*((end-phase)//period-(begin-phase)//period),width)
                            self.assertEqual(fixed(edges, begin, end, True), expected)
                            last = phase + ((end-phase)//period)*period
                            for span in (1,2):
                                first = last - span*period
                                result = reciprocal(edges,end,span,period,True)
                                expected_event = (F(sign,period),end-last,(first,last)) if first >= 0 else (None,None,None)
                                self.assertEqual(result,expected_event)
                            count += 1
        self.assertEqual(count,3150)

    def test_invalid_contract(self):
        with self.assertRaises(ValueError):
            fixed(((1,1),(1,-1)),0,2,True)
        with self.assertRaises(ValueError):
            fixed((),2,2,True)
        with self.assertRaises(ValueError):
            reciprocal((),0,0,3,True)
        with self.assertRaises(ValueError):
            reciprocal(((True,1),),2,1,3,True)
