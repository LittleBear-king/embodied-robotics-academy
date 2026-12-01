"""In-memory synthetic release evidence identity; no actual approval or publish."""
from dataclasses import dataclass, replace
import sys
import unittest

@dataclass(frozen=True)
class Candidate:
    key: str
    input_id: str
    artifact_id: str
    environment_id: str

@dataclass(frozen=True)
class Row:
    role: str
    record_id: str
    candidate: Candidate
    status: str
    scope: str

CURRENT=Candidate("paper-2","input-b","asset-b","env-4")
OLD=Candidate("paper-1","input-a","asset-a","env-3")
SCOPE="synthetic-trajectory"
ROLES=("observation","independent-review","decision")

def package(c):
    return tuple(Row(role,f"{c.key}/{role}",c,status,SCOPE)
                 for role,status in zip(ROLES,("observed","reviewed","paper-only")))

def assess(target,rows,scope=SCOPE):
    if not scope or not target.key:
        raise ValueError("require an explicit paper candidate and scope")
    indexed={row.role:row for row in rows}
    if len(indexed)!=len(rows) or set(indexed)!=set(ROLES):
        return "role missing, duplicate or unknown"
    if len({row.record_id for row in rows})!=len(rows) or any(not r.record_id for r in rows):
        return "record identity reused or missing"
    if any(r.candidate!=target for r in rows):
        return "candidate or material mismatch"
    if any(r.scope!=scope for r in rows): return "scope mismatch"
    if tuple(indexed[r].status for r in ROLES)!=("observed","reviewed","paper-only"):
        return "evidence status incomplete"
    return "paper chain aligns; no actual release"

class Tests(unittest.TestCase):
    def test_current_and_history_both_explicit(self):
        self.assertEqual(assess(CURRENT,package(CURRENT)),
                         "paper chain aligns; no actual release")
        self.assertEqual(assess(OLD,package(OLD)),
                         "paper chain aligns; no actual release")
        self.assertEqual(assess(CURRENT,package(OLD)),"candidate or material mismatch")
    def test_same_candidate_name_different_inputs_not_accepted(self):
        rows=list(package(CURRENT))
        rows[0]=replace(rows[0],candidate=replace(CURRENT,artifact_id="asset-a"))
        self.assertEqual(assess(CURRENT,rows),"candidate or material mismatch")
    def test_approval_only_in_explicit_scope(self):
        rows=list(package(CURRENT))
        rows[2]=replace(rows[2],scope="other")
        self.assertEqual(assess(CURRENT,rows),"scope mismatch")
        rows[2]=replace(rows[2],scope=SCOPE,status="pending")
        self.assertEqual(assess(CURRENT,rows),"evidence status incomplete")
    def test_duplicate_identity_not_evidence(self):
        rows=list(package(CURRENT))
        rows[1]=replace(rows[1],record_id=rows[0].record_id)
        self.assertEqual(assess(CURRENT,rows),"record identity reused or missing")
    def test_missing_unrelated_or_duplicate_role_are_not_silent(self):
        rows=package(CURRENT)
        for candidate in (rows[:2], rows+(rows[0],),
                          rows[:2]+(replace(rows[2],role="other"),)):
            self.assertEqual(assess(CURRENT,candidate),"role missing, duplicate or unknown")
    def test_order_is_not_role_identity(self):
        rows=package(CURRENT)
        self.assertEqual(assess(CURRENT,rows),assess(CURRENT,tuple(reversed(rows))))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for target,rows in ((CURRENT,package(CURRENT)),(CURRENT,package(OLD)),
                            (OLD,package(OLD)),(CURRENT,package(CURRENT)[:2])):
            print(target.key,assess(target,rows))
        print("synthetic audit only; nothing published")
    else: sys.exit("use --test or no argument")
