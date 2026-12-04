import unittest
from copy import deepcopy
from topology import fixture,graph,review

class TopologyTests(unittest.TestCase):
    def test_fixed_routes(self):
        expected={
            "across_segment":("paper-path",("a","sw-a","sw-b","b")),
            "reverse_path":("paper-path",("b","sw-b","sw-a","a")),
            "just_pair":("paper-path",("a","sw-a")),
            "spare_not_joined":("no-paper-path",()),
            "same_label_island":("no-paper-path",()),
            "same_local_endpoint":("paper-path",("c",)),
            "same_space_no_link":("no-paper-path",()),
            "same_loop_labels":("no-paper-path",()),
            "missing_scope":("unknown-endpoint",()),
        }
        m=fixture()
        self.assertEqual(set(m["queries"]),set(expected))
        for name,q in m["queries"].items():
            with self.subTest(name=name):
                self.assertEqual(review(m,q),expected[name])

    def test_edge_is_an_explicit_counterexample(self):
        m=fixture()
        q=m["queries"]["across_segment"]
        before=review(m,q)
        m["segments"]=[]
        self.assertEqual(before[0],"paper-path")
        self.assertEqual(review(m,q),("no-paper-path",()))
        self.assertEqual(review(m,m["queries"]["just_pair"])[0],"paper-path")

    def test_reject_inconsistent_inventory(self):
        original=fixture()
        variants=[
            ("duplicate endpoint",lambda m:m["ends"].append(dict(m["ends"][0]))),
            ("duplicate local label",lambda m:m["ends"].append(dict(m["ends"][0],id="extra"))),
            ("bad pair",lambda m:m["pairs"].append(["a","c"])),
            ("bad segment membership",lambda m:m["segments"].append(["sw-a"])),
            ("span spaces",lambda m:m["segments"][0].append("c")),
        ]
        for reason,change in variants:
            with self.subTest(reason=reason):
                m=deepcopy(original)
                change(m)
                with self.assertRaisesRegex(ValueError,reason):
                    graph(m)
