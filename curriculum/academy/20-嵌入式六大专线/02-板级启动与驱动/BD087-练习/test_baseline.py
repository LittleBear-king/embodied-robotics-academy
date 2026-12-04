from itertools import combinations_with_replacement, product
import unittest
from baseline_model import occupancy, dynamic_peak, total_peak

class Review(unittest.TestCase):
    def test_named_case(self):
        self.assertEqual(occupancy(((0,12),(12,17),(20,24))), (21,24,3))
        self.assertEqual(occupancy(((0,4),(4,10),(12,16))), (14,16,2))
        self.assertEqual(occupancy(((0,15),(15,21),(24,30),(17,21))), (27,30,3))
        self.assertEqual(occupancy(((0,6),(6,13),(16,22))), (19,22,3))
        self.assertEqual(dynamic_peak(((0,3,4),(2,5,7),(5,6,3))), 11)
        self.assertEqual(dynamic_peak(((0,2,8),(2,3,6))), 8)

    def test_independent_spatial(self):
        intervals = tuple((x,y) for y in range(1,6) for x in range(y))
        checked = 0
        for rows in combinations_with_replacement(intervals, 3):
            cells = {p for a,b in rows for p in range(a,b)}
            envelope = set(range(min(cells), max(cells)+1))
            self.assertEqual(occupancy(rows), (len(cells), len(envelope), len(envelope-cells)))
            checked += 1
        self.assertEqual(checked, 680)
        self.assertEqual(occupancy(()), (0,0,0))

    def test_independent_temporal(self):
        candidates = tuple((a,b,w) for b in range(1,4) for a in range(b) for w in (2,5))
        checked = 0
        for windows in product(candidates, repeat=3):
            tally = [0]*3
            for a,b,w in windows:
                for tick in range(a,b):
                    tally[tick] += w
            self.assertEqual(dynamic_peak(windows), max(tally))
            checked += 1
        self.assertEqual(checked,1728)
        self.assertEqual(dynamic_peak(()),0)

    def test_contract(self):
        self.assertEqual(total_peak(19,11,"disjoint"),30)
        self.assertEqual(total_peak(19,11,"included"),19)
        self.assertIsNone(total_peak(19,11,"unknown"))
        for span in ((0,0),(-1,1),(0,65),(False,2)):
            with self.assertRaises(ValueError):
                occupancy((span,))
        for row in ((0,1,0),(0,1,True),(2,1,1)):
            with self.assertRaises(ValueError):
                dynamic_peak((row,))
        with self.assertRaises(ValueError):
            total_peak(10,11,"included")

if __name__ == "__main__":
    unittest.main()
