import unittest
from lab import *
class Lineage(unittest.TestCase):
    def test_multi_parent_merge(self):
        o=planner(GRAPH,["raw_A"])
        self.assertIn("qa_AB",o["impact"])
        self.assertNotIn("raw_B",o["impact"])
        self.assertNotIn("text_B",o["impact"])
    def test_transitive(self):
        o=planner(GRAPH,["raw_A"])
        self.assertEqual(o["impact"]["report"],["raw_A","text_A","qa_AB","manifest","weights","report"])
    def test_eval_independent(self):
        self.assertEqual(set(planner(GRAPH,["raw_C"])["impact"]),{"raw_C","eval_C","report"})
    def test_union(self):
        both=planner(GRAPH,["raw_A","raw_C"])
        self.assertEqual(set(both["impact"]),set(planner(GRAPH,["raw_A"])["impact"])|set(planner(GRAPH,["raw_C"])["impact"]))
    def test_cycle(self):
        with self.assertRaises(ValueError): planner({"a":["b"],"b":["a"]},["a"])
    def test_missing(self):
        with self.assertRaises(ValueError): planner({"a":["b"]},["a"])
    def test_edge_order(self):
        o=planner(GRAPH,["raw_A"])["dependency_order"]
        for d in o:
            for p in GRAPH[d]:
                if p in o: self.assertLess(o.index(p),o.index(d))
if __name__=="__main__":unittest.main()
