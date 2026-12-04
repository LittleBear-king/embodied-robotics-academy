import unittest
from fractions import Fraction as F
from moment import compare,sample

class PlanarMoment(unittest.TestCase):
    def test_distance_to_force_line_not_pivot_distance(self):
        self.assertEqual(compare((4,7),(0,1),F(1,5),8),
                         compare((4,700),(0,1),F(1,5),8))
    def test_tradeoff_and_work(self):
        f=sample()
        a,b=f["inner"],f["outer"]
        self.assertEqual((a["force"],a["stroke"]),(4,F(2,5)))
        self.assertEqual((b["force"],b["stroke"]),(2,F(4,5)))
        self.assertEqual(a["force"]*a["stroke"],b["force"]*b["stroke"])
    def test_dead_center_and_wrong_side(self):
        f=sample()
        self.assertEqual(f["dead"]["state"],"dead_center")
        self.assertEqual(f["wrong_side"]["state"],"would_need_push")
    def test_invalid_unit_direction(self):
        with self.assertRaises(ValueError):
            compare((4,7),(0,2),F(1,5),8)
    def test_rotated_axis(self):
        self.assertEqual(compare((4,7),(0,1),F(1,5),8),
                         compare((-7,4),(-1,0),F(1,5),8))
