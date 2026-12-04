import unittest
from reference import check,fixture

class Reference(unittest.TestCase):
    mode="verified_axial_view"
    def test_parallel_requires_direction(self):
        r=fixture()
        self.assertEqual((r["parallel_same"],r["parallel_reversed"]),("fixture_match","wrong_side"))
    def test_perpendicular_requires_side_and_alignment(self):
        r=fixture()
        self.assertEqual((r["perpendicular_left"],r["oblique"]),("fixture_match","misaligned"))
        self.assertEqual(check((4,-3),(3,4),"perpendicular",self.mode,1),"wrong_side")
    def test_unknown_view(self):
        self.assertEqual(fixture()["perspective"],"view_not_verified")
    def test_zero_and_bad_contract(self):
        self.assertEqual(check((0,0),(3,4),"parallel",self.mode,1),"missing_direction")
        self.assertEqual(check((3,4),(3,4),"parallel",self.mode,0),"invalid_contract")
    def test_different_scale(self):
        self.assertEqual(check(("-2/5","3/10"),(30,40),"perpendicular",self.mode,1),"fixture_match")
