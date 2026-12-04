from itertools import product
import unittest
from model import evaluate,fixture,records

class MatrixChecks(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.good=self.f["examples"]["ok1"]

    def test_named_examples(self):
        want={"ok1":"target-qualified-paper","ok2":"target-qualified-paper","mixed":"target-rejected",
              "unknown":"target-pending","cross-board":"target-rejected"}
        for key,v in self.f["examples"].items():
            got=evaluate(self.f,records(self.f,v))
            self.assertEqual(got["status"],want[key])
            self.assertFalse(got["installed"] or got["runtime_verified"])

    def test_independent_projection(self):
        keys=list(self.good)
        universe=[sorted({r[k] for r in self.f["matrix"]}|{"foreign"}) for k in keys]
        all_legal={tuple(r[k] for k in keys):r["id"] for r in self.f["matrix"]}
        # Enumerate full worlds first, then map each observed projection to its authorized row identities.
        membership={}
        for world in product(*universe):
            for omissions in product((False,True),repeat=len(keys)):
                projection=tuple(None if hidden else v for hidden,v in zip(omissions,world))
                members=membership.setdefault(projection,set())
                if world in all_legal:
                    members.add(all_legal[world])
        for projection,ids in membership.items():
            got=evaluate(self.f,records(self.f,dict(zip(keys,projection))))
            expected=("target-rejected" if not ids else ("target-pending" if None in projection
                      else "target-qualified-paper"))
            self.assertEqual((got["status"],got["possible"]),(expected,sorted(ids)))

    def test_missing_is_not_conflict(self):
        result=evaluate(self.f,records(self.f,self.good|dict(layout=None)))
        self.assertEqual((result["status"],result["unknown"]),("target-pending",["layout"]))

    def test_conflict_order_independent(self):
        x=records(self.f,self.good)
        y=records(self.f,{"layout":"large"})
        for rows in (x+y,y+x):
            r=evaluate(self.f,rows)
            self.assertEqual((r["status"],r["conflicts"]),("target-conflicting",["layout"]))

    def test_scope(self):
        x=records(self.f,self.good)
        for key in ("target","delivery"):
            r=evaluate(self.f,[x[0]|{key:"other"},*x[1:]])
            self.assertEqual((r["status"],r["ignored"]),("target-pending",1))

    def test_authorization_not_replaceable(self):
        r=evaluate(self.f|dict(authorized=False),records(self.f,self.good))
        self.assertEqual(r["status"],"policy-not-authorized")
