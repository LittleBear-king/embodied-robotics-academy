from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import frame,inspect

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class StackDeckTest(unittest.TestCase):
    def test_same_different_unchanged(self):
        d=deepcopy(D)
        x=[("named",("甲像","蓝","校对",1)),("named",("乙像","绿","收尾",0))]
        self.assertEqual(inspect(**d),("same",x,x))
        self.assertEqual(d,D)
        d["sample"]["frames"][0]=76
        self.assertEqual(inspect(**d)[0],"different")

    def test_same_numeric_wrong_build(self):
        d=deepcopy(D);d["sample"]["maps"][0][-1]="错图"
        outcome,b,s=inspect(**d)
        self.assertEqual(outcome,"partial")
        self.assertEqual(s,[("identity",None),("named",("乙像","绿","收尾",0))])

    def test_scope_identity_coverage(self):
        for field,value,out in (("target",[4,6,"甲"],"sample-identity"),
                    ("plan",["新范围",2],"sample-scope"),("coverage",None,"sample-coverage"),
                    ("frames",[75],"sample-coverage")):
            d=deepcopy(D);d["sample"][field]=value
            self.assertEqual(inspect(**d),(out,None,None))

    def test_exclusive_ends_and_overlap(self):
        maps=D["baseline"]["maps"]; cat=D["catalog"]; arch=D["environment"][1]
        self.assertEqual(frame(40,maps,cat,arch),("no-room",None))
        self.assertEqual(frame(28,maps,cat,arch),("no-label",None))
        self.assertEqual(frame(25,maps+[["乙像","绿",24,31,4,"图绿"]],cat,arch),("ambiguous-room",None))
        c=deepcopy(cat);c["图蓝"]["spans"].append([15,21,"别名"])
        self.assertEqual(frame(25,maps,c,arch),("ambiguous-label",None))

    def test_independent_table_of_tiles(self):
        count=0
        for head,origin,width,label,sz,position in product(range(3),range(3),range(1,5),
                                                           range(5),range(1,4),range(9)):
            room=dict(zip(range(head,head+width),range(origin,origin+width)))
            labels={x:x-label for x in range(label,label+sz)}
            r=room.get(position)
            if position not in room:
                expected=("no-room",None)
            elif r not in labels:
                expected=("no-label",None)
            else:
                expected=("named",("纸","蓝","记",labels[r]))
            self.assertEqual(frame(position,[["纸","蓝",head,head+width,origin,"簿"]],
                                   {"簿":{"image":"纸","build":"蓝","arch":"X","spans":[[label,label+sz,"记"]]}},
                                   "X"),expected)
            count+=1
        self.assertEqual(count,4860)

    def test_malformed_and_missing_deck(self):
        for bad in (-1,True,"25"):
            with self.assertRaises(ValueError):
                frame(bad,D["baseline"]["maps"],D["catalog"],D["environment"][1])
        self.assertEqual(frame(25,D["baseline"]["maps"],{},D["environment"][1]),("missing-deck",None))


if __name__=="__main__":
    unittest.main()
