"""Synthetic evidence triage; not a supplier grade or approval."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Claim:
    key: str
    scope: str
    impact: str


@dataclass(frozen=True)
class Piece:
    key: str
    kind: str
    scope: str
    root: str   # origin of fact, not the attached filename
    trace: str
    value: str  # supports or contradicts


SCOPE = "bracket/R08/line-A/J2/lot-T2"
OLD = "bracket/R07/line-A/J2/lot-T1"
CLAIMS = (Claim("setup",SCOPE,"high"), Claim("traceability",SCOPE,"high"),
          Claim("recheck",SCOPE,"high"), Claim("label",SCOPE,"low"))
DECL = tuple(Piece(c.key,"statement",SCOPE,"supplier-narrative","S/page42","supports")
             for c in CLAIMS)
OBS = (Piece("setup","observation",SCOPE,"witness-visit","W/run1","supports"),
       Piece("traceability","observation",SCOPE,"witness-visit","W/case2","supports"),
       Piece("recheck","observation",SCOPE,"witness-visit","W/run3","supports"))
CROSSES = (
    Piece("setup","verification",SCOPE,"witness-visit","summary/copied-W","supports"),
    Piece("traceability","verification",SCOPE,"coded-blind-lookback","B/lot-Q","supports"),
    Piece("recheck","verification",SCOPE,"synthetic-raw-replay","R/run3","contradicts"),
    Piece("label","verification",OLD,"archived-independent","A/old","supports"),
)


def evidence_grade(claim, items):
    allowed = {"statement", "observation", "verification"}
    matching = [p for p in items if p.key == claim.key and p.scope == claim.scope
                and p.trace.strip() and p.root.strip()
                and p.kind in allowed and p.value in {"supports","contradicts"}]
    if not matching:
        return "not assessed"
    if any(p.value == "contradicts" for p in matching):
        return "discrepancy: resolve before strengthening claim"
    observations = {p.root for p in matching if p.kind=="observation"}
    checks = {p.root for p in matching if p.kind=="verification"}
    if any(a!=b for a in observations for b in checks):
        return "corroborated within tested scope"
    if observations or checks:
        return "point evidence only"
    return "declared only"


def report(claims, items):
    return {c.key: (evidence_grade(c,items),c.impact) for c in claims}


class Tests(unittest.TestCase):
    def test_same_declaration_does_not_merge_claims(self):
        a=report(CLAIMS,DECL)
        self.assertEqual(list(a.values()),[("declared only","high")]*3+[("declared only","low")])

    def test_observation_increases_support_only_for_its_own_claim(self):
        a=report(CLAIMS,DECL+OBS)
        self.assertEqual(a["setup"],("point evidence only","high"))
        self.assertEqual(a["label"],("declared only","low"))

    def test_alias_of_same_origin_is_not_independence(self):
        a=report(CLAIMS,DECL+OBS+CROSSES)
        self.assertEqual(a["setup"],("point evidence only","high"))
        self.assertEqual(a["traceability"],("corroborated within tested scope","high"))

    def test_independent_failure_survives_many_supporting_duplicates(self):
        a=report(CLAIMS,DECL*9+OBS*9+CROSSES)
        self.assertTrue(a["recheck"][0].startswith("discrepancy"))
        self.assertEqual(a["traceability"][1],"high")

    def test_wrong_scope_and_incomplete_trace_do_not_count(self):
        c=CLAIMS[-1]
        self.assertEqual(evidence_grade(c,(CROSSES[-1],)),"not assessed")
        p=replace(CROSSES[-1],scope=SCOPE,root="")
        self.assertEqual(evidence_grade(c,(p,)),"not assessed")
        p=replace(p,root="valid",trace="")
        self.assertEqual(evidence_grade(c,(p,)),"not assessed")

    def test_noninterference_across_claims_and_order(self):
        base=DECL+OBS+CROSSES
        self.assertEqual(report(CLAIMS,base), report(CLAIMS,base[::-1]))
        self.assertEqual(report(CLAIMS,base)["setup"], report(CLAIMS,base[1:])["setup"])
        self.assertEqual(report(CLAIMS,base)["label"],("declared only","low"))


if __name__=="__main__":
    for label,records in (("stated",DECL),("observed",DECL+OBS),("all",DECL+OBS+CROSSES)):
        print(label)
        for name,(grade,impact) in report(CLAIMS,records).items():
            print(f"  {name}: {grade}; hypothetical impact={impact}")
    unittest.main()
