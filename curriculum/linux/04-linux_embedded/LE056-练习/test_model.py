import unittest
from itertools import product
from model import RUNTIME,BUILD,cases,closure,inspect

class YoctoTests(unittest.TestCase):
    def test_standard(self):
        v=inspect(cases()["base"])
        self.assertEqual((v["status"],v["runtime"],v["build"],v["hardware"]),
                 ("pass",["diag-run","lib-run"],["host-generator","r-diag","r-lib"],"not_tested"))
    def test_bad_cards(self):
        d={k:inspect(v)["reason"] for k,v in cases().items()}
        self.assertEqual(d,dict(base="matched",missing_layer="layer",machine="machine_or_recipe",
            foreign="foreign_artifact",no_readback="no_readback",extra_dev="contents",extra_host="contents",
            missing_lib="contents",dev_root="matched",ambiguous="provider"))
    def test_independent_closure(self):
        for graph in (RUNTIME,BUILD):
            space=[{n for n,bit in zip(graph,bits) if bit} for bits in product((0,1),repeat=len(graph))]
            eligible=[s for s in space if all(set(graph[n])<=s for n in s)]
            for roots in space:
                expected=set.intersection(*(s for s in eligible if roots<=s))
                self.assertEqual(closure(graph,roots),expected)
    def test_independent_readback(self):
        b=cases()["base"]
        names=("diag-run","diag-dev","lib-run","host-generator")
        for flags,identity in product(product((0,1),repeat=4),(True,False)):
            observed=[n for n,k in zip(names,flags) if k]
            rb=b["readback"]|dict(packages=observed,identity=b["target"] if identity else {})
            want="pass" if flags==(1,0,1,0) and identity else "reject"
            self.assertEqual(inspect(b|{"readback":rb})["status"],want)
    def test_context_fields(self):
        b=cases()["base"]
        for name in b["target"]:
            rb=b["readback"]|{"identity":b["target"]|{name:"other"}}
            self.assertEqual(inspect(b|{"readback":rb})["reason"],"foreign_artifact")
    def test_split_output(self):
        table=cases()
        x,y=(inspect(table[name]) for name in ("base","dev_root"))
        self.assertEqual(x["build"],y["build"])
        self.assertNotEqual(x["runtime"],y["runtime"])
