from itertools import permutations,product
import unittest
from model import cases,digest,fingerprint,inspect,merge,phase,STEPS

class PackageTests(unittest.TestCase):
    def test_standard(self):
        self.assertEqual((inspect(cases()["base"])["status"],inspect(cases()["base"])["product"]),
                         ("pass","not_tested"))
    def test_mutants(self):
        self.assertEqual({k:inspect(v)["status"] for k,v in cases().items()},
             dict(base="pass",source="reject",missing_license="unknown",partial="unknown",
                  truncated="reject",reversed_patches="reject",target="reject",wait_dep="unknown",
                  wrong_destination="reject"))
    def test_independent_order(self):
        for names in permutations(STEPS):
            positions={x:n for n,x in enumerate(names)}
            expected=all(positions[a]<positions[b] for a,b in zip(STEPS,STEPS[1:]))
            rows=[(s,"run","tok") for s in names]
            self.assertEqual(phase(rows,True,"tok","run"),expected)
    def test_gates_oracle(self):
        no_conflict=set(product((True,None),repeat=7))
        for state in product((True,False,None),repeat=7):
            expected="reject" if state not in no_conflict else "pass" if state==(True,)*7 else "unknown"
            self.assertEqual(merge(state),expected)
    def test_hash_known_and_normalization(self):
        self.assertEqual(digest("abc"),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        d=cases()["base"]["input"]
        self.assertEqual(fingerprint(d),fingerprint(dict(reversed(list(d.items())))))
        self.assertNotEqual(fingerprint(d),fingerprint(d|{"patches":list(reversed(d["patches"]))}))
    def test_wrong_lineage(self):
        self.assertIs(phase([(STEPS[0],"old","tok")],False,"tok","new"),False)
        self.assertIs(phase([(STEPS[0],"new","old")],False,"tok","new"),False)
