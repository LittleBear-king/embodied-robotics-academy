import unittest
from buddy import cases, replay

class BuddyTests(unittest.TestCase):
    def test_same_total_different_shape(self):
        data = cases()
        left, right = (replay(data[t]) for t in ("fragmented","merge"))
        self.assertEqual(left[5], ("returned",(0,2,0,0),4))
        self.assertEqual(right[5], ("returned",(0,0,1,0),4))
        self.assertEqual(left[6], ("no-block",(0,2,0,0),4))
        self.assertEqual(right[6], ("taken",(0,0,0,0),0))
        self.assertEqual(right[-1], ("returned",(0,0,0,1),8))

    def test_invalid_and_exhaustion(self):
        data = cases()
        rows = replay(data["invalid"])
        self.assertEqual([r[0] for r in rows], ["invalid-request","invalid-request","taken","invalid-request","returned","unknown-owner"])
        self.assertEqual(rows[0][1:],rows[1][1:])
        self.assertEqual(rows[2][1:],rows[3][1:])
        self.assertEqual(rows[4][1:],rows[5][1:])
        self.assertEqual(replay(data["exhausted"])[-1], ("no-block",(0,0,0,0),0))

    def test_every_row_matches_expected_totals(self):
        expected = {"fragmented":[6,4,2,0,2,4,4], "merge":[6,4,2,0,2,4,0,4,6,8], "exhausted":[0,0], "invalid":[8,8,7,7,8,8]}
        for name, sequence in cases().items():
            self.assertEqual([r[2] for r in replay(sequence)],expected[name])
