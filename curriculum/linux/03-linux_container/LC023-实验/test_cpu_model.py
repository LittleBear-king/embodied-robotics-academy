import unittest
from cpu_model import count_delta,distribute,fixture

class CpuModelTests(unittest.TestCase):
    def test_budgets(self):
        expected={
            "weighted":((("A","75"),("B","25")),"0"),
            "quota_binds":((("A","40"),("B","60")),"0"),
            "demand_binds":((("A","40"),("B","60")),"0"),
            "idle_not_reserved":((("A","0"),("B","100")),"0"),
            "aggregate_budget":((("A","45"),("B","15")),"0"),
            "unused_budget":((("A","40"),("B","30")),"30"),
            "fractional":((("A","20/3"),("B","10/3")),"0")
        }
        self.assertEqual({k:distribute(*v) for k,v in fixture()["budgets"].items()},expected)

    def test_counter_types_are_not_interchangeable(self):
        expected={"same_object":("delta",7),"zero":("delta",0),
                  **dict.fromkeys(("other_object","other_counter","other_epoch"),("incompatible",None)),
                  "same_stage":("bad-stage",None),"regressed":("regressed",None)}
        self.assertEqual({k:count_delta(*v) for k,v in fixture()["counters"].items()},expected)

    def test_bad_declarations(self):
        with self.assertRaises(ValueError):
            distribute(-1,[])
        with self.assertRaises(ValueError):
            distribute(10,[("A",0,5,5)])
        with self.assertRaises(ValueError):
            distribute(10,[("A",1,5,5),("A",1,5,5)])
