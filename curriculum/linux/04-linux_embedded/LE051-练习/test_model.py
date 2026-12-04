import unittest
from itertools import product
from model import GRAPH,closure,grade,inspect,variants

class EvidenceTests(unittest.TestCase):
    def test_base(self):
        b=inspect(variants()["base"])
        self.assertEqual((b["status"],b["boot"]),("pass","not_tested"))
    def test_mutants(self):
        d={k:inspect(v)["status"] for k,v in variants().items()}
        self.assertEqual(d,dict(base="pass",wrong_source="reject",overlay="reject",old_run="reject",
                                 wrong_digest="reject",no_readback="unknown",missing_lib="reject",
                                 residue="reject",staging="unknown"))
    def test_closure_independent(self):
        sets=[{k for k,bit in zip(GRAPH,flags) if bit} for flags in product((False,True),repeat=7)]
        closed=[s for s in sets if all(set(GRAPH[k])<=s for k in s)]
        for roots in sets:
            expected=set.intersection(*(s for s in closed if roots<=s))
            self.assertEqual(closure(roots),expected)
    def test_grade_independent(self):
        nonconflicting=set(product((None,True),repeat=6))
        for xs in product((None,True,False),repeat=6):
            expected="reject" if xs not in nonconflicting else "pass" if xs==(True,)*6 else "unknown"
            self.assertEqual(grade(xs),expected)
    def test_manifest_cannot_rescue_dependency(self):
        b=variants()["base"]
        v=inspect(b|{"run":b["run"]|{"nodes":list(set(GRAPH)-{"hosttools"})}})
        self.assertEqual((v["gates"]["closure"],v["gates"]["contents"]),(False,True))
    def test_source_cache_not_output(self):
        v=inspect(variants()["overlay"])
        self.assertEqual((v["gates"]["source"],v["gates"]["input_match"]),(True,False))
