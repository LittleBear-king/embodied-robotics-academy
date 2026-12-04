import copy
from itertools import product
import json
from pathlib import Path
import unittest
from model import walk

FIX = json.loads(Path(__file__).with_name("cases.json").read_text())


class ResourceLedger(unittest.TestCase):
    def test_hand_two_hops(self):
        d = copy.deepcopy(FIX)
        self.assertEqual(walk(**d), ("candidate",[("raw",16,4),
            ("window",0,0,16,44,4),("window",1,0,44,104,4),
            ("root",104,4),("dependency","砂",2)]))
        self.assertEqual(d, FIX)

    def test_absent_empty_present_not_equal(self):
        for key,value,end in (("ranges",None,"missing-range"),("ranges",[],"candidate"),
                              ("ranges",[[1,5,2]],"uncovered"),("ranges"," ","window")):
            d = copy.deepcopy(FIX)
            d["path"] = [{"child-cap":64,"parent-cap":64,key:value}]
            result, rows = walk(**d)
            self.assertEqual(result,end)
            if end=="candidate":
                self.assertIn(("identity",0,16,16,4),rows)
        d["path"][0].pop("ranges")
        self.assertEqual(walk(**d)[0],"missing-range")

    def test_encoder(self):
        d = copy.deepcopy(FIX)
        d["path"] = []
        for widths,entry,result in (([2,1],[1,3,4],"candidate"),
                ([1,1],[2**32-1,2],"extent"),([1,1],[2**32,1],"encoding"),
                ([1,1],[0,0],"extent"),([2,1],[1,3],"encoding"),
                ([True,1],[0,1],"encoding"),([1,0],[2],"encoding")):
            d["node"].update(bits=widths,reg=entry)
            out,rows=walk(**d)
            self.assertEqual(out,result)
            if out == "candidate":
                self.assertEqual(rows[0],("raw",4294967299,4))

    def test_priorities_and_pending(self):
        for clause,value,end in (("status","disabled","disabled"),("status",None,"candidate"),
                ("binding",False,"binding"),("depends",["泥",2],"provider"),
                ("depends",["砂",True],"parameter"),("depends",["砂"],"dependency-shape")):
            d = copy.deepcopy(FIX)
            d["node"][clause]=value
            self.assertEqual(walk(**d)[0],end)
        d = copy.deepcopy(FIX)
        d["providers"]["砂"]["ready"] = False
        out,rows = walk(**d)
        self.assertEqual(out,"pending")
        self.assertIn(("root",104,4),rows)
        self.assertIn(("dependency","砂",2),rows)

    def test_independent_byte_reference(self):
        d = copy.deepcopy(FIX)
        cards = [(b,p,s) for b,p,s in product(range(4),range(4),range(1,4))
                 if b+s<=6 and p+s<=6]
        count = 0
        for a,n,w,q in product(range(5),range(1,4),cards[:16],cards[::5]):
            d["node"]["reg"]=[a,n]
            windows = [w,q]
            d["path"]=[{"child-cap":8,"parent-cap":8,"ranges":windows}]
            marks = set(range(a,a+n))
            maps = [dict(zip(range(b,b+s), range(p,p+s))) for b,p,s in windows]
            touched = [m for m in maps if marks.intersection(m)]
            out, rows = walk(**d)
            if len(touched)>1:
                self.assertEqual(out,"ambiguous")
            elif not touched or not marks.issubset(touched[0]):
                self.assertEqual(out,"uncovered")
            else:
                image = {touched[0][x] for x in marks}
                self.assertEqual(out,"candidate")
                self.assertIn(("root",min(image),len(image)),rows)
            count += 1
        self.assertEqual(count,2400)

    def test_domain_and_bounds(self):
        d=copy.deepcopy(FIX)
        d["path"][1]["child-cap"]=63
        self.assertEqual(walk(**d)[0],"domain")
        d["path"]=[{"child-cap":64,"parent-cap":19,"ranges":[]}]
        self.assertEqual(walk(**d)[0],"extent")
        d["path"][0]["ranges"]=[[12,15,8]]
        self.assertEqual(walk(**d)[0],"window")
        d["path"]=[{"child-cap":64,"parent-cap":64,"ranges":[[12,40,8],[16,44,4]]}]
        self.assertEqual(walk(**d)[0],"ambiguous")


if __name__=="__main__":
    unittest.main()
