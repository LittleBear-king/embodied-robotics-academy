import unittest
from degrees import rank, stats, fixture
class SmallSystem(unittest.TestCase):
    def test_redundant_row_and_drive(self):
        f=fixture()
        a=f['three_columns_same_rank']
        self.assertEqual((a['constraint_rank'],a['physical_local_dof'],a['input_columns'],a['actuated_local_rank'],a['visible_local_rank']),(1,3,3,2,1))
    def test_greater_visibility_not_more_actuation(self):
        f=fixture()
        a,b=f['three_columns_same_rank'],f['one_more_independent_measure']
        self.assertEqual(a['actuated_local_rank'],b['actuated_local_rank'])
        self.assertEqual(b['visible_local_rank']-a['visible_local_rank'],1)
    def test_duplicate_axis(self):
        a=fixture()['two_drives_singular_toy']
        self.assertEqual(a['actuated_local_rank'],1)
    def test_reject_motion_that_breaks_loop(self):
        with self.assertRaises(ValueError):
            stats([[1,1]],[[1,0]],[[1,0]])
    def test_repeating_constraint_alias(self):
        self.assertEqual(rank([[1,2],[2,4],[3,6]]),1)
    def test_dimension_error(self):
        with self.assertRaises(ValueError):rank([[1,2],[1]])
