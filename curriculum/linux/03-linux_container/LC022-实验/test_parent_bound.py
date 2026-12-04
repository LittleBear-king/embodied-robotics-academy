import unittest
from parent_bound import fixtures,review

class ParentTests(unittest.TestCase):
    def test_fixture(self):
        baseline=(60,("child",))
        end=(40,("parent",))
        expected={
            "parent_becomes_tight":("reviewed",(baseline,end,9)),
            "tie":("reviewed",(baseline,(40,("parent","root")),9)),
            "root_becomes_tight":("reviewed",(baseline,(30,("root",)),9)),
            "zero_residue":("reviewed",(baseline,(0,("parent",)),9)),
            "scope_changed":("wrong-identity",()),
            "epoch_changed":("wrong-identity",()),
            "stage_repeated":("bad-stage",()),
            "incomplete":("incomplete-budget",()),
            "bad_budget":("bad-budget",()),
            "counter_regressed":("counter-regressed",(baseline,end)),
        }
        self.assertEqual({k:review(x) for k,x in fixtures().items()},expected)

    def test_outer_budget_is_not_the_sum_of_nested_residuals(self):
        samples=fixtures()["parent_becomes_tight"]
        self.assertEqual(review(samples)[1][1][0],40)
        self.assertEqual(samples[1]["caps"]["child"],60)
        self.assertEqual(samples[1]["caps"]["parent"],75)
