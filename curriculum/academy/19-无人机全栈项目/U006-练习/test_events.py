from unittest import TestCase,main
from events import *
class T(TestCase):
    def test_replay(self):
        r=audit(FIXTURE)
        self.assertEqual(r["receive_order"],["e0","e2","e1","e3","e4","e5"])
        self.assertEqual(r["sample_order"],{"boot-a":["e0","e1","e2","e3"],"boot-b":["e4","e5"]})
        self.assertEqual(r["earlier_than_seen"],["e1"])
        self.assertEqual(r["receive_gaps_ms"],[20,20,0,60,19])
    def test_dup(self):
        with self.assertRaises(ValueError): audit(FIXTURE+[("e1","boot-b",30,1120)])
    def test_regress(self):
        with self.assertRaises(ValueError): audit([("a","x",1,5),("b","x",2,4)])
    def test_equal_receive(self):
        self.assertEqual(audit([("b","x",0,5),("a","x",1,5)])["receive_order"],["b","a"])
    def test_equal_sample(self):
        self.assertEqual(audit([("b","x",0,5),("a","x",0,5)])["sample_order"]["x"],["a","b"])
    def test_bad_types(self):
        for tick in [True,-1,1.2]:
            with self.assertRaises(ValueError): audit([("a","x",tick,5)])
    def test_empty(self): self.assertEqual(audit([])["sample_order"],{})
if __name__=="__main__": main()
