from fractions import Fraction as F
from itertools import product
from pathlib import Path
import unittest
import json

from model import partition,registry,report

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


class TestPaper(unittest.TestCase):
    def test_cards(self):
        result=report(DATA)
        self.assertEqual(list(result["not_paper_complete"].values()),
                         ["outside","missing","blocked","wrong identity","unregistered","outside","missing"])
        r=result["details"]
        self.assertEqual(r["S1"]["out_of_field"],1)
        self.assertEqual(r["S1"]["counts"],dict(X=2,U=0,C=0,H=0))
        self.assertEqual(r["S3"]["coverage"],r["S4"]["coverage"])
        self.assertEqual(r["S8"]["counts"],dict(X=0,U=2,C=0,H=0))
        self.assertIsNone(r["S5"]["coverage"])
        with self.assertRaises(ValueError):
            registry(DATA["templates"]+DATA["templates"][:1])
        with self.assertRaises(ValueError):
            partition({(1,"g")},set(),[(1,"g","clear"),(1,"g","hit")])

    def test_set_complement(self):
        cells=((0,"a"),(1,"a"),(0,"b"),(1,"b"))
        subsets=[{c for c,t in zip(cells,d) if t} for d in product((False,True),repeat=4)]
        checked=0
        for need,field in product(subsets[1:],subsets):
            overlap=need&field
            for values in product((None,"clear","hit"),repeat=4):
                empty={c for c,v in zip(cells,values) if v=="clear"}
                occupied={c for c,v in zip(cells,values) if v=="hit"}
                groups={"X":need-field,"U":overlap-(empty|occupied),"C":overlap&empty,
                        "H":overlap&occupied}
                data=[(*c,v) for c,v in zip(cells,values) if v is not None]
                result=partition(need,field,data)
                self.assertEqual(result["counts"],{k:len(s) for k,s in groups.items()})
                self.assertEqual({k:{(t,g) for t,g,l in result["cells"] if k==l}
                                  for k in groups},groups)
                self.assertEqual(F(result["coverage"]),F(len(overlap&(empty|occupied)),len(need)))
                self.assertEqual(result["status"]=="paper complete",need<=field&empty)
                checked+=1
        self.assertEqual(checked,19440)

    def test_shift(self):
        before=partition({(1,"a"),(2,"b")},{(1,"a")},[(1,"a","hit")])
        after=partition({(6,"c"),(7,"d")},{(6,"c")},[(6,"c","hit")])
        self.assertEqual({k:v for k,v in before.items() if k!="cells"},
                         {k:v for k,v in after.items() if k!="cells"})
