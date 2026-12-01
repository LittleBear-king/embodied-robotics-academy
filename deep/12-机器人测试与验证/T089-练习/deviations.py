"""Synthetic deviation triage, never grants authority or execution."""
from dataclasses import dataclass,replace
import unittest
import sys

@dataclass(frozen=True)
class Case:
    id: str
    scope: str
    critical: bool
    verified: bool
    exception_candidate: bool
    expires: int | None
    reviser: str | None
    trigger: str | None
    residual: str | None

BASE=Case("paper-a","paper-demo",False,True,True,8,"paper-reviewer",
          "candidate or observation changes","paper display may lag")
CRITICAL=replace(BASE,id="paper-b",critical=True)
MISSING=replace(BASE,id="paper-c",verified=False)

def review(c,scope,tick):
    if not c.id or not scope or type(tick)!=int or tick<0:
        raise ValueError("explicit synthetic case, scope and time")
    if c.scope!=scope: return "out of stated paper scope"
    if not c.verified: return "unknown evidence"
    if c.critical or not c.exception_candidate: return "not acceptable under paper contract"
    if c.expires is None or not all((c.reviser,c.trigger,c.residual)):
        return "unknown review or remaining-risk evidence"
    if tick>=c.expires: return "expired; reconsideration evidence missing"
    return "temporary paper review candidate; not permission"

class Tests(unittest.TestCase):
    def test_three_are_distinct(self):
        self.assertEqual(review(BASE,"paper-demo",0),"temporary paper review candidate; not permission")
        self.assertEqual(review(CRITICAL,"paper-demo",0),"not acceptable under paper contract")
        self.assertEqual(review(MISSING,"paper-demo",0),"unknown evidence")
    def test_expired_at_exact_boundary(self):
        self.assertIn("temporary",review(BASE,"paper-demo",7))
        self.assertIn("expired",review(BASE,"paper-demo",8))
    def test_identity_and_residual_not_optional(self):
        self.assertIn("out of stated",review(BASE,"paper-other",0))
        for field in ("reviser","trigger","residual","expires"):
            self.assertIn("unknown",review(replace(BASE,**{field:None}),"paper-demo",0))
    def test_false_scope_does_not_transfer(self):
        self.assertIn("not acceptable",review(replace(BASE,exception_candidate=False),"paper-demo",0))
        self.assertIn("unknown",review(replace(CRITICAL,verified=False),"paper-demo",0))
    def test_invalid_ledger_time(self):
        with self.assertRaises(ValueError): review(BASE,"paper-demo",-1)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for c in (BASE,CRITICAL,MISSING): print(c.id,review(c,"paper-demo",0))
        print(BASE.id,"endpoint",review(BASE,"paper-demo",8))
        print("paper candidates only, no actual acceptance or release")
    else: sys.exit("use --test or no argument")
