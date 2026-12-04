from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import compare,judge,rows_from_slots

D=json.loads(Path(__file__).with_name("cases.json").read_text())
K=D["target"]


class TestStall(unittest.TestCase):
    def test_default(self):
        d=deepcopy(D)
        tag,a,b,diff=compare(**d)
        self.assertEqual((tag,diff),("bounds",(-2,2)))
        self.assertEqual(a,(["progress","ready","dependency","running","unknown","progress","unassigned","unknown"],
                            (4,6),(1,4),"undecided"))
        self.assertEqual(b,(["progress","dependency","ready","ready","unknown","progress","dependency","unknown"],
                            (4,6),(2,4),"undecided"))
        self.assertEqual(d,D)

    def test_identity_conflict_and_idempotence(self):
        rows=[[0,"progress",K,"甲","no"],[0,"progress",K,"甲","no"],
              [0,"state",K,"甲","blocked"],[0,"dependency",K,"甲","pending"],
              [0,"progress",[3,7,"青"],"甲","yes"],[0,"progress",K,"旧","yes"]]
        self.assertEqual(judge(rows,K,"甲",1,0),(["dependency"],(1,1),(1,1),"over"))
        rows.append([0,"progress",K,"甲","yes"])
        self.assertEqual(judge(rows,K,"甲",1,0),(["unknown"],(0,1),(0,1),"undecided"))

    def test_missing_source_is_not_zero(self):
        for p,count in ((None,(0,1)),("yes",(0,0)),("no",(1,1))):
            rows=rows_from_slots([(p,"ready",None)],K,"甲")
            tag,span,_,_=judge(rows,K,"甲",1,0)
            self.assertEqual(span,count)
            self.assertEqual(tag,[{None:"unknown","yes":"progress","no":"ready"}[p]])

    def test_gates(self):
        d=deepcopy(D);d["sample"]["scope"].append("额外")
        self.assertEqual(compare(**d)[0],"sample-scope")
        d=deepcopy(D);d["baseline"]["coverage"]=None
        self.assertEqual(compare(**d)[0],"baseline-coverage")
        d=deepcopy(D);d["sample"]["contract"][0]="另一负载"
        self.assertEqual(compare(**d)[0],"sample-contract")

    def test_independent_possible_worlds(self):
        # Independent tags feed an oracle of allowed (stall, attributed dependency) completions.
        choices={"progress":((0,0),),"ready":((1,0),),"running":((1,0),),
                 "dependency":((1,1),),"unassigned":((1,0),(1,1)),
                 "unknown":((0,0),(1,0),(1,1))}
        cards={"progress":("yes","blocked","pending"),"ready":("no","ready",None),
               "running":("no","running",None),"dependency":("no","blocked","pending"),
               "unassigned":("no","blocked",None),"unknown":(None,"ready",None)}
        count=0
        for labels in product(cards,repeat=4):
            records=rows_from_slots([cards[x] for x in labels],K,"甲")
            possible=[(sum(x[0] for x in world),sum(x[1] for x in world))
                      for world in product(*(choices[x] for x in labels))]
            for limit in range(5):
                tags,a,b,d=judge(records,K,"甲",4,limit)
                self.assertEqual(tags,list(labels))
                self.assertEqual(a,(min(x[0] for x in possible),max(x[0] for x in possible)))
                self.assertEqual(b,(min(x[1] for x in possible),max(x[1] for x in possible)))
                decisions={x[0]>limit for x in possible}
                self.assertEqual(d,"over" if decisions=={True} else "within" if decisions=={False} else "undecided")
                count+=1
        self.assertEqual(count,6480)

    def test_bad_shape(self):
        for row in ([True,"state",K,"甲","ready"],[0,"state",K,"甲","other"],
                    [0,"state",[4,True,"青"],"甲","ready"],[0,"state",K]):
            with self.assertRaises(ValueError):
                judge([row],K,"甲",1,0)


if __name__=="__main__":
    unittest.main()
