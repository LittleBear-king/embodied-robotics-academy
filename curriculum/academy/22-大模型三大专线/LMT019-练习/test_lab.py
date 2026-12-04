import unittest
from lab import *
class BilingualTrace(unittest.TestCase):
    def test_mismatch(self):
        self.assertEqual([(x["source"],x["fields"]) for x in audit(SRC,DST,EDGES)],
                         [("p2",["negative"]),("p3",["unit"])])
    def test_swapped(self):
        d=audit(SRC,DST,[("p2","q1"),("p1","q2"),("p3","q3")])
        self.assertIn("event",d[0]["fields"]); self.assertIn("count",d[1]["fields"])
    def test_orphans(self):
        d=audit(SRC,DST,[("p1","q1"),("p2","qx")])
        self.assertEqual([x["kind"] for x in d].count("unmapped_target"),2)
        self.assertEqual([x["kind"] for x in d].count("unknown_id"),1)
    def test_duplicate(self):
        self.assertIn("cardinality",[x["kind"] for x in audit(SRC,DST,EDGES+[EDGES[0]])])
    def test_no_mismatch(self):
        self.assertEqual(audit(SRC,{b:SRC[a] for a,b in EDGES},EDGES),[])
    def test_missing_not_none(self):
        self.assertEqual(audit({"p":{"unit":None}},{"q":{}},[("p","q")])[0]["fields"],["unit"])
    def test_order(self):
        self.assertEqual(audit(SRC,DST,EDGES),audit(SRC,DST,EDGES[::-1]))
if __name__=="__main__":unittest.main()
