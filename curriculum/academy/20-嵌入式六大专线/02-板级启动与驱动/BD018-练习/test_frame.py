from dataclasses import replace
from itertools import permutations,product
import unittest
from frame import Card, classify

def card(key,value,run="paper-a",image="demo-v1"):
    return Card(run,image,key,value)

FULL=(card("shape","basic"),card("origin","task"),
      card("site","copy-step"),card("hint","access"))

class Frame(unittest.TestCase):
    def test_presence_grid(self):
        for flags in product((False,True),repeat=4):
            raw=[row for row,flag in zip(FULL,flags) if flag]
            expected=("context","copy-step","access") if all(flags) else ("missing",None,None)
            self.assertEqual(classify(raw),expected)

    def test_order_and_scope(self):
        for rows in permutations(FULL):
            self.assertEqual(classify(rows+rows),("context","copy-step","access"))
        for attr,val in (("run","old"),("image","old")):
            self.assertEqual(classify((*FULL[:-1],replace(FULL[-1],**{attr:val}))),
                             ("missing",None,None))
        self.assertEqual(classify((*FULL[:-1],card("hint","unknown"))),
                         ("context","copy-step","unknown"))

    def test_shape_origin_domain(self):
        for shape,origin,site in product(("basic","extended"),
                  ("task","handler"),("copy-step","listener","unknown")):
            expected=("unsupported",None,None) if shape!="basic" or origin!="task" else (
                ("unresolved",None,None) if site=="unknown" else ("context",site,"access"))
            self.assertEqual(classify((card("shape",shape),card("origin",origin),
                                      card("site",site),card("hint","access"))),expected)

    def test_illegal_card(self):
        for rows in ((*FULL,card("hint","unknown")), (card("other","basic"),),
                     (card("origin",""),), (card("shape","raw"),)):
            with self.assertRaises(ValueError):
                classify(rows)
