"""Invented category ledger for teaching; no transport, environment, settings or real release."""
from dataclasses import dataclass,replace
import sys
import unittest

ROLES={"paper-transit":("container","closure","transit_window"),
       "paper-use":("clearance","exposure","use_window"),
       "paper-maintenance":("access","history")}

@dataclass(frozen=True)
class Row:
    item:str
    revision:str
    phase:str
    role:str
    result:bool | None

def scope(phase, revision, rows):
    if phase not in ROLES: return {"state":"not in toy contract","real_release":False}
    needed=ROLES[phase]
    selected={}
    for x in rows:
        if x.revision!=revision or x.phase!=phase: continue
        if x.role not in needed or x.role in selected: raise ValueError("unexpected or repeated toy role")
        if x.result is not None and type(x.result)!=bool: raise ValueError("expect a toy evidence state")
        selected[x.role]=x
    return {"confirmed_problem":[k for k in needed if k in selected and selected[k].result is False],
            "unknown":[k for k in needed if k not in selected or selected[k].result is None],
            "matched":[k for k in needed if k in selected and selected[k].result is True],
            "real_release":False}

SAMPLE=tuple(Row("d"+str(i),"r1","paper-transit",k,True) for i,k in enumerate(ROLES["paper-transit"]))
SAMPLE+=(Row("u1","r1","paper-use","clearance",False),
         Row("u2","r1","paper-use","exposure",None),
         Row("u3","r1","paper-use","use_window",True),
         Row("m1","r1","paper-maintenance","access",True))

class Tests(unittest.TestCase):
    def test_transit_does_not_authorize_use(self):
        self.assertEqual(scope("paper-transit","r1",SAMPLE)["matched"],list(ROLES["paper-transit"]))
        a=scope("paper-use","r1",SAMPLE)
        self.assertEqual((a["confirmed_problem"],a["unknown"]),(["clearance"],["exposure"]))
        self.assertFalse(a["real_release"])
    def test_missing_maintenance_history_not_known_good(self):
        self.assertEqual(scope("paper-maintenance","r1",SAMPLE)["unknown"],["history"])
    def test_new_revision_does_not_inherit_any(self):
        self.assertEqual(scope("paper-transit","r2",SAMPLE)["unknown"],list(ROLES["paper-transit"]))
    def test_closed_package_not_a_motion_envelope(self):
        self.assertEqual(scope("paper-use","r1",SAMPLE[:3])["unknown"],list(ROLES["paper-use"]))
    def test_no_duplicate_or_outside_scope(self):
        with self.assertRaises(ValueError): scope("paper-transit","r1",(*SAMPLE,SAMPLE[0]))
        self.assertIn("not in",scope("other","r1",SAMPLE)["state"])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for p in ROLES: print(p,scope(p,"r1",SAMPLE))
        print("Only invented roles; no physical conditions, operations, handling or approval.")
    else: sys.exit("use --test or no argument")
