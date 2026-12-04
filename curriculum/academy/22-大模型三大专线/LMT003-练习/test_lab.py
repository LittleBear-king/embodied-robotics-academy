import unittest
from lab import *
class Roles(unittest.TestCase):
    def test_three_counts(self):
        r=target_rows(DEMO)
        self.assertEqual([sum(x[k] for x in r) for k in ["transcript","assistant","final"]],[20,5,3])
    def test_literal_header(self):
        a=[r for r in target_rows(DEMO) if r["value"]=="<assistant>"]
        self.assertEqual(len(a),3); self.assertTrue(all(not r["assistant"] for r in a))
    def test_truncation(self):
        r=target_rows(DEMO,14)
        self.assertEqual(sum(x["final"] for x in r),0)
        self.assertEqual(sum(x["assistant"] for x in r),2)
    def test_empty_stop(self):
        t=serialize([("assistant",[])])
        self.assertEqual(mask(t,"assistant",0),[False,False,True])
        self.assertFalse(any(mask(t,"assistant",0,False)))
    def test_no_assistant(self):
        self.assertFalse(any(x["final"] for x in target_rows([("user",["嗨"])])))
    def test_exact_predecessor(self):
        self.assertTrue(all(r["loss_from"]==r["index"]-1 for r in target_rows(DEMO) if r["assistant"]))
    def test_unknown_role(self):
        with self.assertRaises(ValueError): serialize([("operator",[])])
if __name__=="__main__":unittest.main()
