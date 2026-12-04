import copy
import itertools
import unittest
from model import modify, prefix, recover, sampled, settings

def independent(f,n,flaws):
    bad=set(flaws)
    old_complete=n<5 and "no-old" not in bad
    new_complete=n>=3 and not (bad&{"drop-new-zero","bad-hash","wrong-owner"})
    active=5 if (n>=4 or "premature-pointer" in bad) else (None if "pointer-lost" in bad else 4)
    if "pointer-lost" in bad and "premature-pointer" not in bad:
        active=None
    if active==5 and new_complete and n>=4:
        return 5,"active"
    if active==4 and old_complete:
        return 4,"active"
    if old_complete and "fallback-denied" not in bad:
        return 4,"protected"
    return None,"isolated"

class Tests(unittest.TestCase):
    def setUp(self):
        self.f=settings()

    def test_nominal_prefix(self):
        self.assertEqual([recover(self.f,prefix(self.f,n))["chosen"] for n in range(6)],
                          [4,4,4,4,5,5])

    def test_independent_exhaustive(self):
        f=self.f
        faults=("drop-new-zero","bad-hash","wrong-owner","pointer-lost","no-old","fallback-denied",
                "premature-pointer")
        for n,bits in itertools.product(range(6),itertools.product([False,True],repeat=7)):
            plan=[k for k,v in zip(faults,bits) if v]
            s=modify(f,prefix(f,n),plan)
            x=recover(f,s)
            self.assertEqual((x["chosen"],x["reason"]),independent(f,n,plan))

    def test_seeded_and_idempotent(self):
        f=self.f
        for n, faults in sampled(f):
            s=modify(f,prefix(f,n),faults)
            expect=copy.deepcopy(s)
            p=recover(f,s)
            self.assertEqual((p["chosen"],p["reason"]),independent(f,n,faults))
            self.assertEqual(p,recover(f,s))
            self.assertEqual(s,expect)
            if p["chosen"] is not None:
                g=p["chosen"]
                self.assertEqual(p["payload"],{"map":f"mapping-{g}","zero":f"zero-{g}"})

    def test_cross_generation_identical_value(self):
        s=prefix(self.f,4)
        s["members"][5]["zero"]["gen"]=4
        self.assertEqual(recover(self.f,s)["chosen"],4)

    def test_complete_unpublished_and_guesses(self):
        s=prefix(self.f,3)
        self.assertEqual(recover(self.f,s)["chosen"],4)
        s["pointer"]=5
        self.assertEqual(recover(self.f,s)["chosen"],4)
        s["pointer"]=7
        s["fallback"]=False
        self.assertIsNone(recover(self.f,s)["chosen"])

    def test_cleanup_requires_health_and_permission(self):
        s=modify(self.f,prefix(self.f,5),["drop-new-zero"])
        self.assertEqual(recover(self.f,s),{"chosen":None,"reason":"isolated","payload":{}})
        s=modify(self.f,prefix(self.f,4),["pointer-lost","fallback-denied"])
        self.assertIsNone(recover(self.f,s)["chosen"])
        s=modify(self.f,prefix(self.f,4),["pointer-lost"])
        self.assertEqual(recover(self.f,s)["reason"],"protected")
