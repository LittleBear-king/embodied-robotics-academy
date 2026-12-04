import unittest
from history import factorial,DATA

class BranchTests(unittest.TestCase):
    def test_pairing(self):
        r=factorial(DATA,True)
        self.assertEqual(r["bare_gap"],[1,1,0])
        self.assertEqual(r["skin_gap"],[4,4,3])
        self.assertEqual(r["extra_gap"],[3,3,3])
    def test_sign_is_preserved(self):
        rows={**DATA,"bare_up":DATA["bare_down"],"bare_down":DATA["bare_up"]}
        self.assertEqual(factorial(rows,True)["bare_gap"],[-1,-1,0])
    def test_common_offset_does_not_affect_branch_gap(self):
        rows={**DATA,"skin_up":tuple(x+8 for x in DATA["skin_up"]),
                     "skin_down":tuple(x+8 for x in DATA["skin_down"])}
        self.assertEqual(factorial(rows,True),factorial(DATA,True))
    def test_inconsistent_conditions(self):
        self.assertEqual(factorial(DATA,False),{"state":"conditions_not_matched"})
    def test_points_must_have_pairs(self):
        self.assertEqual(factorial({**DATA,"bare_up":(0,9)},True),{"state":"unpaired"})
    def test_missing_is_not_zero(self):
        self.assertEqual(factorial({**DATA,"bare_up":(0,None,19)},True),{"state":"missing"})
