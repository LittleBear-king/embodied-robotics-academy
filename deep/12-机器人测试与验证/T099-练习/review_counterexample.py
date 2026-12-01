"""Fictional documentary review, never a sign-off for physical use."""
from dataclasses import dataclass,replace
import sys
import unittest

@dataclass(frozen=True)
class Record:
    identity: str
    scene: str
    contract: str
    observed: int | None

@dataclass(frozen=True)
class Claim:
    revision: str
    scope: tuple[str,...]
    inherited_from: str | None = None

DOMAIN=("table","stage","backstage")
ORIGINAL=Claim("r1",DOMAIN)
RECORDS=(Record("a","table","paper-v1",2),Record("b","stage","paper-v1",5),
         Record("c","backstage","paper-v1",None),Record("off","table","other",9))

def evaluate(claim, records):
    if len(set(claim.scope))!=len(claim.scope) or not claim.scope or not set(claim.scope)<=set(DOMAIN):
        raise ValueError("invalid paper scope")
    considered={k:[] for k in claim.scope}
    ids=set()
    for r in records:
        if r.identity in ids: raise ValueError("duplicate recorded identity")
        ids.add(r.identity)
        if r.contract=="paper-v1" and r.scene in considered:
            if r.observed is not None:
                if type(r.observed)!=int: raise ValueError("toy integer expected")
                considered[r.scene].append(r.observed)
    return {key: ("counterexample" if any(v>4 for v in vs) else
                  "observed within paper rule" if vs else "unknown")
            for key,vs in considered.items()}

def narrow(original, corrected_scope, new_revision):
    if not new_revision or new_revision==original.revision or not corrected_scope:
        raise ValueError("create a distinct documented revision")
    if not set(corrected_scope)<set(original.scope) or len(set(corrected_scope))!=len(corrected_scope):
        raise ValueError("scope correction must strictly narrow original")
    return Claim(new_revision,tuple(corrected_scope),original.revision)

def report(claim, records):
    return {"revision":claim.revision,"predecessor":claim.inherited_from,
            "states":evaluate(claim,records),"physical_release":False}

class Test(unittest.TestCase):
    def test_three_states(self):
        self.assertEqual(evaluate(ORIGINAL,RECORDS),{"table":"observed within paper rule",
                         "stage":"counterexample","backstage":"unknown"})
    def test_correction_leaves_original_readable(self):
        fixed=narrow(ORIGINAL,("table",),"r2")
        self.assertEqual(report(fixed,RECORDS)["predecessor"],"r1")
        self.assertEqual(evaluate(ORIGINAL,RECORDS)["stage"],"counterexample")
        self.assertEqual(evaluate(fixed,RECORDS),{"table":"observed within paper rule"})
        self.assertFalse(report(fixed,RECORDS)["physical_release"])
    def test_missing_never_zero(self):
        self.assertEqual(evaluate(ORIGINAL,RECORDS)["backstage"],"unknown")
        rows=tuple(replace(r,observed=0) if r.identity=="c" else r for r in RECORDS)
        self.assertEqual(evaluate(ORIGINAL,rows)["backstage"],"observed within paper rule")
    def test_no_silent_scope_expansion_or_same_revision(self):
        for scope, rev in [(( "table",),"r1"),(("table","new"),"r2"),(DOMAIN,"r2")]:
            with self.assertRaises(ValueError): narrow(ORIGINAL,scope,rev)
    def test_order_irrelevant_but_duplicate_not_allowed(self):
        self.assertEqual(evaluate(ORIGINAL,RECORDS),evaluate(ORIGINAL,reversed(RECORDS)))
        with self.assertRaises(ValueError): evaluate(ORIGINAL,(*RECORDS,RECORDS[0]))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for c in (ORIGINAL,narrow(ORIGINAL,("table",),"r2")): print(report(c,RECORDS))
        print("Fictional review only; the original record of conflict remains.")
    else: sys.exit("use --test or no argument")
