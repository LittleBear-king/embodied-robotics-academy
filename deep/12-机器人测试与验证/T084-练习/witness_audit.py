"""Paper witness and fixed observation fixtures. Not real authentication or sign-off."""
from dataclasses import dataclass,replace
from hashlib import sha256
import sys
import unittest

@dataclass(frozen=True)
class Witness:
    role: str
    person: str
    source: str
    raw_ref: str
    candidate: str
    result: str

TOY_RAW=b'paper:entry=2;finish=7\n'
REF="d4b11cda41852630cd3a635fbef8e3573a90e12cce9a13e7b12e1f7e1e380650"
TARGET="paper/demo-7"
A=Witness("executor","person-a","direct-run",REF,TARGET,"seen")
B=Witness("reviewer","person-b","independent-manual",REF,TARGET,"paper-match")

def review(witnesses,payload,target=TARGET,raw_ref=REF):
    if not target or not raw_ref: raise ValueError("explicit frozen scope needed")
    roles={w.role:w for w in witnesses}
    if len(roles)!=len(witnesses) or set(roles)!={"executor","reviewer"}:
        return "roles unproven"
    a,b=roles["executor"],roles["reviewer"]
    if not all((a.person,b.person,a.source,b.source)) or a.person==b.person or a.source==b.source:
        return "independent role or source not evidenced"
    if {a.candidate,b.candidate}!={target} or {a.raw_ref,b.raw_ref}!={raw_ref}:
        return "frozen candidate or raw reference mismatch"
    if sha256(payload).hexdigest()!=raw_ref:
        return "raw observation unavailable or changed"
    if (a.result,b.result)!=("seen","paper-match"):
        return "result incomplete or dissent preserved"
    return "paper review aligns; no actual approval"

class Tests(unittest.TestCase):
    def test_control_and_role_order(self):
        self.assertIn("no actual approval",review((A,B),TOY_RAW))
        self.assertEqual(review((A,B),TOY_RAW),review((B,A),TOY_RAW))
    def test_role_and_source_are_both_required(self):
        self.assertEqual(review((A,replace(B,person=A.person)),TOY_RAW),
                         "independent role or source not evidenced")
        self.assertEqual(review((A,replace(B,source=A.source)),TOY_RAW),
                         "independent role or source not evidenced")
    def test_same_text_summary_not_raw(self):
        modified=b'paper:finish=7;entry=2\n'
        self.assertEqual(review((A,B),modified),"raw observation unavailable or changed")
    def test_reference_cannot_be_reissued_by_witness(self):
        data=b'paper:entry=2;finish=8\n';digest=sha256(data).hexdigest()
        self.assertEqual(review((replace(A,raw_ref=digest),replace(B,raw_ref=digest)),data),
                         "frozen candidate or raw reference mismatch")
    def test_dissent_and_mismatched_candidate_do_not_pass(self):
        self.assertEqual(review((A,replace(B,result="dissent")),TOY_RAW),
                         "result incomplete or dissent preserved")
        self.assertEqual(review((A,replace(B,candidate="old")),TOY_RAW),
                         "frozen candidate or raw reference mismatch")
    def test_missing_and_duplicate_role(self):
        self.assertEqual(review((A,),TOY_RAW),"roles unproven")
        self.assertEqual(review((A,B,B),TOY_RAW),"roles unproven")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for rows,payload in (((A,B),TOY_RAW),((A,replace(B,source=A.source)),TOY_RAW),
                             ((A,B),b"same reused conclusion"),
                             ((A,replace(B,result="dissent")),TOY_RAW)):
            print(review(rows,payload))
    else: sys.exit("use --test or no argument")
