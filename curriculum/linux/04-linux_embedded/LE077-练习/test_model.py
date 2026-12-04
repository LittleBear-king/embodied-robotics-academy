from itertools import product
import unittest
from model import cards,evaluate,fixture

class Distinctions(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.c=self.f["context"]

    def test_reference(self):
        good="supported-in-window"
        for k,v in self.f["examples"].items():
            got=evaluate(self.c,cards(self.c,v))["status"]
            applied={x for x,y in got.items() if y==good}
            self.assertEqual(applied,set() if k=="unknown" else (set(got) if k=="coexist" else {k}))

    def test_independent_truth_grid(self):
        names=("idle-entry","idle-residency","idle-exit-window","active","request-selects-low",
           "effective-fits-selection","thermal-policy","cap-applied","work-cap-bound")
        for items in product((True,False,None),repeat=9):
            expect=[]
            for i in (0,3,6):
                ternary=items[i:i+3]
                expect.append(("not-supported-in-window" if ternary.count(False)>0 else
                               ("supported-in-window" if ternary.count(True)==3 else "unknown")))
            status=evaluate(self.c,cards(self.c,dict(zip(names,items))))["status"]
            self.assertEqual([status[k] for k in ("idle","dvfs","thermal")],expect)

    def test_conflict_and_repeat(self):
        c=cards(self.c,self.f["examples"]["thermal"])
        m=c[0]|dict(value=False)
        self.assertEqual(evaluate(self.c,c+c),evaluate(self.c,c))
        self.assertEqual(evaluate(self.c,[m]+c)["status"]["thermal"],"conflicting")
        self.assertEqual(evaluate(self.c,c+[m])["status"]["thermal"],"conflicting")

    def test_wrong_scope_or_window(self):
        rows=cards(self.c,self.f["examples"]["dvfs"])
        for patch in (dict(domain="Q"),dict(epoch="A"),dict(clock="N"),dict(seen=-1),dict(seen=10),
                      dict(seen=True),dict(value=1)):
            out=evaluate(self.c,[rows[0]|patch,*rows[1:]])
            self.assertEqual((out["status"]["dvfs"],out["ignored"]),("unknown",1))

    def test_temperature_is_not_cap(self):
        raw=cards(self.c,{"thermal-policy":True,"cap-applied":False,"work-cap-bound":True})
        self.assertEqual(evaluate(self.c,raw)["status"]["thermal"],"not-supported-in-window")
        raw=cards(self.c,{"thermal-policy":True,"cap-applied":True})
        self.assertEqual(evaluate(self.c,raw)["status"]["thermal"],"unknown")

    def test_unrelated_is_not_evidence(self):
        result=evaluate(self.c,cards(self.c,{"frequency-low":True}))
        self.assertEqual(set(result["status"].values()),{"unknown"})
        self.assertEqual(result["ignored"],1)
