from itertools import product
from pathlib import Path
import json
import unittest
from model import domain,predict,reference,summarize,evaluate

CARDS=json.loads(Path(__file__).with_name("cases.json").read_text())


class Offline(unittest.TestCase):
    def test_fixed_reference(self):
        a,b=(evaluate(CARDS,h) for h in (False,True))
        self.assertEqual(a["score"],dict(tp=1,tn=2,fp=0,fn=1,unscored=1,miss="1/2",false="0"))
        self.assertEqual(b["score"],dict(tp=2,tn=1,fp=1,fn=0,unscored=1,miss="0",false="1/2"))
        self.assertEqual(b["events"]["D"]["reason"],"clear")
        self.assertEqual(b["events"]["C"]["reason"],"hit")
        self.assertEqual(a["events"]["E"]["count"]["unknown"],1)
        self.assertIsNone(summarize([(True,False)])["miss"])
        self.assertIsNone(summarize([(True,True)])["false"])
        self.assertIsNone(summarize([(True,None)])["miss"])
        with self.assertRaises(ValueError):
            evaluate(CARDS+CARDS[:1],True)

    def test_sets(self):
        dom=domain(0,2,["a","b"])
        full=set(dom)
        seen=0
        for obs in product(("hit","clear",None),repeat=4):
            h={key for key,x in zip(dom,obs) if x=="hit"}
            c={key for key,x in zip(dom,obs) if x=="clear"}
            u=full-(h|c)
            records=[(*key,x) for key,x in zip(dom,obs) if x is not None]
            for worlds in product((True,False,None),repeat=4):
                pos={key for key,x in zip(dom,worlds) if x is True}
                neg={key for key,x in zip(dom,worlds) if x is False}
                label=True if pos else False if neg==full else None
                self.assertIs(reference(dom,[(*key,x) for key,x in zip(dom,worlds)]),label)
                self.assertEqual(predict(dom,records,False)[0],bool(h))
                self.assertEqual(predict(dom,records,True)[0],bool(h|u))
                seen+=1
        self.assertEqual(seen,6561)

    def test_transform(self):
        changed=[dict(card,start=card["start"]+17,end=card["end"]+17,
                      obs=[(t+17,"new"+c,v) for t,c,v in card["obs"]],
                      world=[(t+17,"new"+c,v) for t,c,v in card["world"]],
                      region=["new"+c for c in card["region"]]) for card in CARDS]
        for option in (True,False):
            self.assertEqual(evaluate(CARDS,option),evaluate(changed,option))
