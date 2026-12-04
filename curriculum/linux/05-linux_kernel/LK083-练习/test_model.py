from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import compare,graph

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class GraphTest(unittest.TestCase):
    def test_hand_answer_and_input(self):
        d=deepcopy(D)
        self.assertEqual(compare(**d),("paired",(10,5),(12,7),(2,2)))
        self.assertEqual(d,D)

    def test_scope_clocks_and_direction(self):
        d=deepcopy(D);d["sample"]["enabled"].append("额外")
        self.assertEqual(compare(**d)[0],"sample-scope")
        d=deepcopy(D);d["sample"]["contract"][0]="接收"
        self.assertEqual(compare(**d)[0],"sample-contract")
        d=deepcopy(D);d["sample"]["events"][-1][2]="钟乙"
        self.assertEqual(compare(**d),("complete/clock",(10,5),None,None))

    def test_loss_is_not_zero(self):
        for lost in (None,1,True):
            d=deepcopy(D);d["sample"]["lost"]=lost
            self.assertEqual(compare(**d),("complete/coverage",(10,5),None,None))
        d=deepcopy(D);d["sample"]["events"].pop()
        self.assertEqual(compare(**d),("complete/missing",(10,5),None,None))

    def test_out_of_flow_and_impossible_structure(self):
        d=deepcopy(D); d["sample"]["events"][2][1]=[4,6,"批青"]
        self.assertEqual(compare(**d)[0],"complete/structure")
        d=deepcopy(D); d["sample"]["events"][3][3]=9
        self.assertEqual(compare(**d)[0],"complete/structure")
        d=deepcopy(D); d["sample"]["events"][2][5]="A"
        self.assertEqual(compare(**d)[0],"complete/structure")

    def test_independent_tick_union(self):
        checks=0
        for l,g,r,c,h in product(range(5),range(5),range(5),range(4),range(4)):
            a=2; b=a+l; d=b+c; e=d+g; f=e+h; z=f+r
            target=D["target"]
            rows=[]
            for edge,time,id_,parent,name in (
              ("in",a,"A",None,"接纳"),("in",b,"B","A","分装"),
              ("in",b,"C","B","核对"),("out",d,"C","B","核对"),
              ("out",d,"B","A","分装"),("in",e,"D","A","分装"),
              ("out",f,"D","A","分装"),("out",z,"A",None,"接纳")):
                rows.append([edge,target,"钟甲",time,id_,parent,name])
            card=dict(D["sample"],events=rows)
            minutes=set(range(a,z))
            covered=set(range(b,d))|set(range(e,f))
            self.assertEqual(graph(card,target,D["scope"]),
                             ("complete",(len(minutes),len(minutes-covered))))
            checks+=1
        self.assertEqual(checks,2000)

    def test_bad_shape(self):
        for col,v in ((3,True),(3,32),(4,3),(0,"unknown")):
            d=deepcopy(D);d["sample"]["events"][-1][col]=v
            with self.assertRaises(ValueError):
                compare(**d)


if __name__=="__main__":
    unittest.main()
