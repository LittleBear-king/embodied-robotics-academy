"""Synthetic written-site acceptance matrix; cannot execute or authorize."""
from dataclasses import dataclass,replace
import unittest
import sys

REQUIRED={"mission","space","priority","witness","pause","domain","user","original","residual"}
CANDIDATE="paper-duck/rc3"
SCOPE="paper-hall/short-demo"
GOOD={
    "mission":"task-card",
    "space":"scope-table",
    "priority":"risk-plan",
    "witness":"witness-log",
    "pause":"event-log",
    "domain":"difference-card",
    "user":"task-result",
    "original":"archive-ref",
    "residual":"review-note",
}

@dataclass(frozen=True)
class Row:
    topic: str
    source: str
    candidate: str
    scope: str
    status: str

def complete():
    return tuple(Row(k,v,CANDIDATE,SCOPE,"observed") for k,v in GOOD.items())

def review(rows):
    seen=set()
    good=set()
    gaps=[]
    for r in rows:
        if r.topic in seen: gaps.append((r.topic,"duplicate evidence"))
        seen.add(r.topic)
        if r.topic not in REQUIRED: gaps.append((r.topic,"unrecognized topic")); continue
        if r.candidate!=CANDIDATE or r.scope!=SCOPE:
            gaps.append((r.topic,"wrong candidate or scope")); continue
        if r.source!=GOOD[r.topic]:
            gaps.append((r.topic,"source does not match")); continue
        if r.status!="observed":
            why={"failed":"observed failure","pending":"not yet observed"}
            gaps.append((r.topic,why.get(r.status,"unknown evidence status"))); continue
        good.add(r.topic)
    gaps+= [(k,"required role missing") for k in sorted(REQUIRED-seen)]
    return ("hold in paper exercise" if gaps else "tabletop complete; no actual authorization",
            tuple(sorted(good)),tuple(gaps))

class Audit(unittest.TestCase):
    def test_all_roles_still_no_actual_authorization(self):
        state,good,gaps=review(complete())
        self.assertEqual(set(good),REQUIRED)
        self.assertFalse(gaps)
        self.assertIn("no actual authorization",state)
    def test_every_required_role_individually_missing(self):
        for key in REQUIRED:
            state,good,gaps=review(tuple(r for r in complete() if r.topic!=key))
            self.assertIn((key,"required role missing"),gaps)
            self.assertNotIn(key,good)
            self.assertEqual(state,"hold in paper exercise")
    def test_failure_pending_unknown_retained(self):
        rows=tuple(replace(r,status={"witness":"pending","user":"failed","domain":"?"}.get(r.topic,r.status))
                   for r in complete())
        self.assertIn(("witness","not yet observed"),review(rows)[2])
        self.assertIn(("user","observed failure"),review(rows)[2])
        self.assertIn(("domain","unknown evidence status"),review(rows)[2])
    def test_wrong_scope_and_duplicate_not_promoted(self):
        rows=complete()
        wrong=replace(rows[0],scope="paper-warehouse")
        self.assertIn(("mission","wrong candidate or scope"),review((wrong,*rows[1:]))[2])
        self.assertIn(("mission","duplicate evidence"),review(rows+(rows[0],))[2])
    def test_sources_do_not_substitute_roles(self):
        rows=complete()
        self.assertIn(("mission","source does not match"),
                      review((replace(rows[0],source=rows[1].source),*rows[1:]))[2])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(review(complete()))
        print(review(tuple(replace(x,status="failed") if x.topic=="user" else x
                           for x in complete() if x.topic!="original")))
    else: sys.exit("use --test or no argument")
