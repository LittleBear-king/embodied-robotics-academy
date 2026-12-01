"""Synthetic mission cards; no network, sensors, jobs or actual authorization."""
from dataclasses import dataclass, replace
import sys
import unittest

@dataclass(frozen=True)
class Mission:
    place: str
    audience: str
    goal: str
    version: str
    window: str

SHOW=Mission("paper-hall","staff","short-demo","r1","open-slot")
WARE=Mission("paper-warehouse","staff","short-move","r1","closed-slot")
REQUESTS=(SHOW,WARE,replace(SHOW,audience="visitors"),replace(SHOW,goal="carry"),
          replace(WARE,window="open-slot"),replace(SHOW,version="r2"))
ALLOWED={SHOW,WARE,replace(SHOW,audience="visitors")}
EVIDENCE={SHOW,replace(WARE,window="open-slot")}

def classify(request,allowed,evidence):
    if not isinstance(request,Mission) or any(not isinstance(k,str) or not k.strip() for k in
            (request.place,request.audience,request.goal,request.version,request.window)):
        return "identity missing"
    if request not in allowed:
        return "outside stated paper scope"
    if request not in evidence:
        return "scope stated, no matching observation"
    return "paper claim only; no actual permission"

class Tests(unittest.TestCase):
    def test_known_cases(self):
        self.assertEqual([classify(q,ALLOWED,EVIDENCE) for q in REQUESTS],
                         ["paper claim only; no actual permission",
                          "scope stated, no matching observation",
                          "scope stated, no matching observation",
                          "outside stated paper scope",
                          "outside stated paper scope",
                          "outside stated paper scope"])
    def test_observation_not_permission(self):
        sea=replace(SHOW,place="paper-outside")
        self.assertEqual(classify(sea,ALLOWED,{sea}),"outside stated paper scope")
    def test_allowance_unrelated_observation_not_coverage(self):
        self.assertEqual(classify(WARE,ALLOWED,EVIDENCE),
                         "scope stated, no matching observation")
    def test_change_one_dimension_not_inherited(self):
        for change in (dict(place="next"),dict(goal="next"),dict(audience="other"),
                       dict(version="r9"),dict(window="closed-slot")):
            self.assertEqual(classify(replace(SHOW,**change),ALLOWED,EVIDENCE),
                             "outside stated paper scope")
    def test_blank_not_a_default(self):
        self.assertEqual(classify(replace(SHOW,place=" "),ALLOWED,EVIDENCE),"identity missing")
    def test_same_scope_candidate_remains_paper(self):
        self.assertIn("no actual permission",classify(SHOW,{SHOW},{SHOW}))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for mission in REQUESTS: print(mission,classify(mission,ALLOWED,EVIDENCE))
    else: sys.exit("use --test or no argument")
