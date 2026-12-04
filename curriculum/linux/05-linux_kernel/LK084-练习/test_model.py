from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import unittest
from model import evaluate

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class LockTime(unittest.TestCase):
    def test_default_and_input(self):
        d=deepcopy(D)
        state,rows,est=evaluate(**d)
        self.assertEqual(state,"conditional")
        self.assertEqual(rows,[("complete",x) for x in ((2,4,6),(5,7,12),(3,6,9),(4,5,9))])
        self.assertEqual(est,((3,3,6),(-1,1,0),(1,2,3),(2,1,3)))
        self.assertEqual(d,D)

    def test_unpaired(self):
        changes=[("clock",lambda a:a["events"][2].__setitem__(2,"钟乙")),
                 ("missing",lambda a:a["events"][2][1].__setitem__(1,6)),
                 ("ambiguous",lambda a:a["events"].append(a["events"][2])),
                 ("order",lambda a:a["events"][2].__setitem__(3,9)),
                 ("coverage",lambda a:a.__setitem__("lost",None)),
                 ("coverage",lambda a:a.__setitem__("complete",False)),
                 ("scope",lambda a:a["scope"].append("额外")),
                 ("contract",lambda a:a["window"].__setitem__(1,39))]
        for expected,alter in changes:
            d=deepcopy(D);alter(d["arms"][3]);tag,rows,est=evaluate(**d)
            self.assertEqual((tag,rows[3],est),("unpaired",(expected,None),None))

    def test_balanced_constant_additive_reference(self):
        checks=0
        for base1,base2,wt,ht,wp,hp in product(range(4,7),range(4,7),range(-1,3),
                                                range(-1,3),range(-1,3),range(-1,3)):
            d=deepcopy(D)
            for a in d["arms"]:
                b=base1 if a["block"]=="AB" else base2
                extra=(wt,ht) if a["mode"]=="B" else (0,0)
                after=(wp,hp) if a["position"]==2 else (0,0)
                w,h=tuple(b+v+x for v,x in zip(extra,after))
                for row,t in zip(a["events"],(3,3+w,3+w+h)):
                    row[-1]=t
            tag,_,est=evaluate(**d)
            self.assertEqual(tag,"conditional")
            self.assertEqual(est[2:],((wt,ht,wt+ht),(wp,hp,wp+hp)))
            checks+=1
        self.assertEqual(checks,2304)

    def test_order_layout(self):
        d=deepcopy(D);d["arms"]=d["arms"][:2]+[d["arms"][1],d["arms"][0]]
        self.assertEqual(evaluate(**d),("layout",[],None))

    def test_half_grid_and_foreign_records(self):
        d=deepcopy(D)
        d["arms"][1]["events"][-1][-1]+=1
        d["arms"][2]["events"].append(["acquire",[3,6,"甲"],"钟甲",13])
        self.assertEqual(evaluate(**d)[2][2],(1,Fraction(5,2),Fraction(7,2)))

    def test_bad_event_shapes(self):
        for i,x in ((3,True),(3,40),(0,"unlock-other"),(1,[3,7,1])):
            d=deepcopy(D);d["arms"][0]["events"][0][i]=x
            with self.assertRaises(ValueError):
                evaluate(**d)


if __name__=="__main__":
    unittest.main()
