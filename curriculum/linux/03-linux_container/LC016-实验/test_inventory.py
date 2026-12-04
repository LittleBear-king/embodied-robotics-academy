import unittest
from inventory import fixture,review

class InventoryTest(unittest.TestCase):
    def test_queries(self):
        expected={
            "left_name":("found",("a-m",)), "left_observer":("found",("a-m",)),
            "right_name":("found",("b-m",)), "semaphore_name":("found",("a-s",)),
            "segment_name":("found",("a-h",)), "posix_queue":("found",("a-q",)),
            "found_denied":("model-denied",("a-m",)), "reader_allowed":("model-allowed",("a-m",)),
            "owner_allowed":("model-allowed",("b-m",)), "wrong_scope":("wrong-scope",()),
            "no_local_queue":("not-observed",()), "duplicate":("ambiguous",()),
            "socket_out":("out-of-model",()), "posix_shm_out":("out-of-model",()),
            "unknown_view":("unknown-view",())
        }
        m=fixture()
        self.assertEqual(set(expected),set(m["queries"]))
        for name,q in m["queries"].items():
            with self.subTest(name=name):
                self.assertEqual(review(m,q),expected[name])

    def test_inventory_order_cannot_break_ambiguity(self):
        m=fixture()
        q=m["queries"]["duplicate"]
        self.assertEqual(review(m,q),review(dict(m,objects=list(reversed(m["objects"]))),q))

    def test_foreign_objects_do_not_fill_a_local_gap(self):
        m=fixture()
        q=m["queries"]["no_local_queue"]
        rows=[r for r in m["objects"] if r[0]=="paper-b"]
        self.assertEqual(review(dict(m,objects=rows),q),review(m,q))
