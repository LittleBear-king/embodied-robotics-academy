from itertools import product
import unittest
from model import BASE,cases,simulate,fingerprint

class Proof(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),11)
        for label,a,b in rows:
            with self.subTest(case=label):
                self.assertEqual(a,b)

    def test_projection(self):
        before=fingerprint(BASE)
        for choices in product(("n","w","h"),repeat=3):
            events=[]
            for view,k in zip(("a","b","r"),choices):
                if k!="n":
                    events.append((view,"write" if k=="w" else "hide",
                                   "/studio/card",view if k=="w" else None))
            states=simulate(events+[(v,"read","/studio/card",None) for v in ("a","b","r")],
                            dict(a=True,b=True,r=False))[-3:]
            expected=[[v,"U:"+v] if k=="w" else [None,"HIDE"] if k=="h"
                      else ["base-card","L"] for v,k in zip(("a","b"),choices)]
            self.assertEqual([s[1:] for s in states],expected+[["base-card","L"]])
        self.assertEqual(fingerprint(BASE),before)

    def test_per_run_isolation(self):
        simulate([("a","hide","/studio/card",None)],dict(a=True))
        self.assertEqual(simulate([("a","read","/studio/card",None)],dict(a=True)),
                         [["OBSERVED","base-card","L"]])
