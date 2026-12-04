import unittest
from tree import delta,effective,fixture

class TreeTests(unittest.TestCase):
    def test_limits(self):
        d=fixture()
        expected={"ancestor_binds":("upper-bound",70),"leaf_binds":("upper-bound",30),
                  "no_finite_limit":("upper-bound","max"),"record_missing":("unknown-limit",None),
                  "not_forwarded":("not-exposed",None),"not_in_model":("unknown-controller",None)}
        self.assertEqual({k:effective(d,*x) for k,x in d["limits"].items()},expected)

    def test_pairs(self):
        d=fixture()
        expected={"leaf_steps":("delta",7),"branch_steps":("delta",17),
                  **dict.fromkeys(("mixed_object","mixed_scope","mixed_epoch","mixed_counter","other_run"),("incompatible",None)),
                  "regressed":("counter-regressed",None),"same_stage":("bad-order",None)}
        self.assertEqual({k:delta(*x) for k,x in d["pairs"].items()},expected)

    def test_bad_ancestry_is_not_an_infinite_limit(self):
        d=fixture()
        d["nodes"]["branch"]["parent"]="leaf"
        self.assertEqual(effective(d,"leaf","budget"),("invalid-path",None))
