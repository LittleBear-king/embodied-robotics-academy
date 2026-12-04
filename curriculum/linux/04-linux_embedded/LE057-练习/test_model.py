import unittest
from itertools import product
import json
from model import signatures,candidate,changes,report,GRAPH,FIXTURE
BASE=json.loads(FIXTURE.read_text())["before"]

class SignatureTests(unittest.TestCase):
    def test_standard(self):
        b=report()
        self.assertEqual(b["direct"],["configure"])
        self.assertEqual(b["propagated"],["compile","package","image"])
        self.assertEqual(b["candidates"],dict(source="match",configure="wrong_key",compile="wrong_key",
            package="wrong_key",image="wrong_key",doc_source="unknown",doc_build="absent"))
        self.assertEqual(b["restored"],"not_tested")
    def test_independent_propagation(self):
        effect={"source":{"compile","package","image"},"configure":{"compile","package","image"},
                "compile":{"package","image"},"package":{"image"},"image":set(),
                "doc_source":{"doc_build"},"doc_build":set()}
        for bits in product((True,False),repeat=7):
            roots={n for n,k in zip(effect,bits) if k}
            expected=set.union(set(),*(effect[x] for x in roots))
            r=changes(BASE,BASE|{x:"revised" for x in roots})
            self.assertEqual(set(r["direct"]),roots)
            self.assertEqual(set(r["propagated"]),expected)
            self.assertEqual(set(r["changed"]),roots|expected)
    def test_candidate_table(self):
        truth={(True,True,True):"match",(True,True,False):"unavailable",(True,True,None):"unknown"}
        for owner,exists,key,read in product(("x","y"),(True,False),("a","b"),(True,False,None)):
            expected="foreign" if owner!="x" else "absent" if not exists else "wrong_key" if key!="a" else (
                truth[exists,key=="a",read])
            self.assertEqual(candidate("x","a",dict(owner=owner,exists=exists,key=key,readable=read)),expected)
        self.assertEqual(candidate("x","a",None),"unknown")
    def test_unconsumed(self):
        self.assertEqual(signatures(BASE),signatures(BASE|{"memo":"another"}))
    def test_canonical(self):
        self.assertEqual(signatures(BASE),signatures(dict(reversed(list(BASE.items())))))
    def test_overlap(self):
        r=changes(BASE,BASE|{"configure":"revised","package":"revised"})
        self.assertIn("package",set(r["direct"])&set(r["propagated"]))
        self.assertEqual(len(r["changed"]),4)
