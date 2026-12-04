from unittest import TestCase,main
from mass import *
class T(TestCase):
    def test_base(self):
        self.assertEqual(audit(ROWS),dict(by_kind_g={"purchased":[90,100],"structure":[130,148],"unknown":[2,8]},bounded_subtotal_g=[222,256],total_g=[222,None],unresolved=["label"]))
    def test_resolved(self): self.assertEqual(audit([*ROWS[:3], ("label","unknown",1,2,3,"test"),ROWS[-1]])["total_g"],[224,259])
    def test_order(self): self.assertEqual(audit(ROWS),audit(reversed(ROWS)))
    def test_duplicate(self):
        with self.assertRaises(ValueError): audit(ROWS+ROWS[:1])
    def test_bad_interval(self):
        for lo,hi in ((7,1),(-1,3),(True,2),(None,4)):
            with self.assertRaises(ValueError): audit([("x","unknown",1,lo,hi,"test")])
    def test_bad_source(self):
        with self.assertRaises(ValueError): audit([("x","structure",1,1,1," ")])
    def test_bad_qty(self):
        for q in (True,0,-1):
            with self.assertRaises(ValueError): audit([("x","purchased",q,1,1,"test")])
    def test_zero(self): self.assertEqual(audit([("x","unknown",1,0,0,"synthetic zero")])["total_g"],[0,0])
if __name__=="__main__": main()
