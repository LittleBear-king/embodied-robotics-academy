import unittest
from protection import delta,fixture,protect

class ProtectionTests(unittest.TestCase):
    def test_budget_cases(self):
        ex={
            "enough":("covered",(("A","50"),("B","30")),"20"),
            "oversubscribed":("scaled",(("A","75/2"),("B","45/2")),"0"),
            "underused_protection":("covered",(("A","20"),("B","30")),"10"),
            "no_current_use":("covered",(("A","0"),("B","30")),"30"),
            "zero_pool":("scaled",(("A","0"),("B","0")),"0"),
            "explicit_zero_claim":("covered",(("A","0"),("B","0")),"9"),
            "fractional":("scaled",(("A","8/3"),("B","16/3")),"0"),
            "missing":("missing",(),None),"duplicate":("invalid",(),None)
        }
        self.assertEqual({k:protect(*x) for k,x in fixture()["budgets"].items()},ex)

    def test_counter_scope_and_order(self):
        ex={"local":("delta",3),"tree":("delta",7),"zero":("delta",0),
            **dict.fromkeys(("other_scope","other_epoch","other_event"),("incompatible",None)),
            "backward":("regressed",None),"no_stage_change":("bad-stage",None)}
        self.assertEqual({k:delta(*x) for k,x in fixture()["counters"].items()},ex)

    def test_no_shared_budget_use_from_previous_call(self):
        data=fixture()["budgets"]
        baseline=protect(*data["enough"])
        protect(*data["oversubscribed"])
        self.assertEqual(protect(*data["enough"]),baseline)
