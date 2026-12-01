"""Fictional, offline gate rehearsal. No compliance or actual release permit."""
from dataclasses import dataclass, replace
from datetime import date
import unittest


@dataclass(frozen=True)
class Requirement:
    key: str
    source: str
    basis: str
    scope: str
    expected: str
    reviewer: str
    applicability: str = "applicable"


@dataclass(frozen=True)
class Record:
    key: str
    kind: str
    scope: str
    owner: str
    trace: str
    passed: bool


@dataclass(frozen=True)
class ExceptionNote:
    key: str
    scope: str
    issuer: str
    trace: str
    expires: date


TODAY = date(2032, 6, 1)  # arbitrary test date, not machine time
OLD, NEW = "bracket/R07/line-A/J2", "bracket/R08/line-A/J2"
REQ = (
    Requirement("A-track", "legal", "fictional jurisdiction review pending", NEW,
                "", "separate legal/compliance review", "unknown"),
    Requirement("C-dim", "contract", "fictional annex C-4 rev2", NEW,
                "dimension check", "customer-q"),
    Requirement("C-pack", "contract", "fictional annex C-4 rev2", NEW,
                "packing check", "customer-q"),
    Requirement("I-repeat", "internal", "fictional decision Q-9 rev3", NEW,
                "pilot replay", "inhouse-q"),
    Requirement("I-old", "internal", "fictional scoping memo Q-11", NEW,
                "", "inhouse-q", "excluded"),
)
DIM = Record("C-dim","dimension check",NEW,"q-lab","D8/page2",True)
PACK = Record("C-pack","packing check",NEW,"q-lab","P8/page1",True)
REPEAT = Record("I-repeat","pilot replay",NEW,"q-lab","R8/page7",True)


def review(requirements, records, notes, today):
    """Evidence triage only, an exception never yields full approval."""
    ids = [r.key for r in requirements]
    if len(ids) != len(set(ids)):
        raise ValueError("ambiguous requirement identity")
    states = {}
    for row in requirements:
        if not row.basis.strip() or row.source not in {"legal","contract","internal"}:
            states[row.key] = "blocked: source unresolved"
            continue
        if row.source == "legal":
            states[row.key] = "separate assessment: no legal result"
            continue
        if row.applicability == "excluded":
            states[row.key] = "out of scope per listed determination"
            continue
        if row.applicability != "applicable":
            states[row.key] = "blocked: applicability unresolved"
            continue
        linked = [a for a in records if a.key == row.key and a.scope == row.scope
                  and a.kind == row.expected and a.owner.strip() and a.trace.strip()]
        if len(linked) > 1:
            states[row.key] = "blocked: conflicting or duplicate evidence"
        elif linked and not linked[0].passed:
            states[row.key] = "blocked: adverse evidence"
        elif linked:
            states[row.key] = "evidence present; not approved"
        elif row.source == "contract" and any(
                n.key == row.key and n.scope == row.scope and n.trace.strip()
                and n.issuer == row.reviewer and today <= n.expires for n in notes):
            states[row.key] = "exception documented; not full approval"
        else:
            states[row.key] = "blocked: matching evidence missing"
    return states


class Tests(unittest.TestCase):
    def test_complete_document_records_still_are_not_approval(self):
        r=review(REQ,(DIM,PACK,REPEAT),(),TODAY)
        self.assertEqual(r["C-dim"],"evidence present; not approved")
        self.assertEqual(r["A-track"],"separate assessment: no legal result")
        self.assertEqual(r["I-old"],"out of scope per listed determination")

    def test_old_revision_trace_owner_wrong_kind(self):
        for d in (replace(DIM,scope=OLD),replace(DIM,owner=""),
                  replace(DIM,trace=""),replace(DIM,kind="pretty photo")):
            self.assertIn("missing",review(REQ,(d,),(),TODAY)["C-dim"])

    def test_exception_expiry_scope_authority_and_source(self):
        n=ExceptionNote("C-pack",NEW,"customer-q","EX-3",TODAY)
        self.assertIn("not full approval",review(REQ,(DIM,), (n,), TODAY)["C-pack"])
        for bad in (replace(n,scope=OLD), replace(n,issuer="seller"),
                    replace(n,expires=date(2032,5,31))):
            self.assertIn("missing",review(REQ,(DIM,), (bad,), TODAY)["C-pack"])
        for key,expected in (("A-track","separate assessment"),("I-repeat","missing")):
            self.assertIn(expected,review(REQ,(DIM,), (replace(n,key=key),),TODAY)[key])

    def test_negative_result_never_covered_by_missing_doc_exception(self):
        n=ExceptionNote("C-pack",NEW,"customer-q","EX-3",TODAY)
        r=review(REQ,(replace(PACK,passed=False),),(n,),TODAY)
        self.assertEqual(r["C-pack"],"blocked: adverse evidence")

    def test_duplicate_matching_record_and_duplicate_requirements(self):
        self.assertIn("duplicate",review(REQ,(DIM,DIM),(),TODAY)["C-dim"])
        with self.assertRaises(ValueError):
            review(REQ+(REQ[1],),(DIM,),(),TODAY)

    def test_unknown_does_not_become_excluded(self):
        r=review((replace(REQ[1],applicability="unknown"),),(DIM,),(),TODAY)
        self.assertEqual(r["C-dim"],"blocked: applicability unresolved")
        r=review((replace(REQ[1],basis=""),),(DIM,),(),TODAY)
        self.assertEqual(r["C-dim"],"blocked: source unresolved")


if __name__=="__main__":
    for label,items,notes in (
        ("mixed", (replace(DIM,scope=OLD),REPEAT),()),
        ("all operational evidence", (DIM,PACK,REPEAT),()),
        ("scoped missing-document exception",(DIM,REPEAT),
         (ExceptionNote("C-pack",NEW,"customer-q","EX-3",TODAY),)),
    ):
        print(label)
        for key,state in review(REQ,items,notes,TODAY).items():
            print(" ",key,state)
    unittest.main()
