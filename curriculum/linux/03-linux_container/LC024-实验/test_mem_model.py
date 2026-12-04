import unittest
from mem_model import delta,fixture,review

class MemTest(unittest.TestCase):
    def test_charges(self):
        a="model-accepted"
        b="model-rejected"
        expected={
            "below_notice":(a,(),()), "notice_not_denial":(a,(),("leaf","parent")),
            "parent_blocks":(b,("parent",),()), "leaf_blocks":(b,("leaf",),()),
            "both_block":(b,("leaf","parent"),()),
            "leaf_open_not_parent_open":(b,("parent",),()),
            "hard_equal":(a,(),()), "missing_parent":("incomplete",(),())
        }
        self.assertEqual({k:review(v) for k,v in fixture()["charges"].items()},expected)

    def test_counter_boundaries(self):
        expected={"local":("delta",3),"tree":("delta",7),"zero":("delta",0),
                  **dict.fromkeys(("wrong_scope","wrong_kind","wrong_epoch"),("incompatible",None)),
                  "same_stage":("bad-stage",None),"backward":("regressed",None)}
        self.assertEqual({k:delta(*v) for k,v in fixture()["counters"].items()},expected)

    def test_same_counter_does_not_represent_amount(self):
        data=fixture()
        self.assertEqual(delta(*data["counters"]["local"]),("delta",3))
        a,b=(data["charges"][k] for k in ("notice_not_denial","parent_blocks"))
        self.assertEqual(a["request"],b["request"])
        self.assertNotEqual(review(a),review(b))
