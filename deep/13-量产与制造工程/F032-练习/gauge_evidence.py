"""Synthetic gauge evidence review only; not a calibration or approval workflow."""
from copy import deepcopy
from datetime import date
from fractions import Fraction as F
import argparse
import unittest

BASE = {
    "reading": {"id":"reading-07","gauge":"gauge-A","channel":"length-A",
                "at":"2026-06-12","value_mm":"20.03","temperature_c":"21"},
    "certificate": {"id":"cert-18","gauge":"gauge-A","channel":"length-A",
                    "reference_ids":["reference-model","reference-root"],
                    "valid_from":"2026-06-01","until":"2026-07-01",
                    "range_mm":["10","30"],"temp_c":["18","25"],
                    "error_mm":"0.03","u_expanded_mm":"0.05"},
    "reference_chain": [
        {"id":"reference-model","parent":"reference-root","valid_from":"2026-05-02",
         "until":"2026-08-01","range_mm":["0","50"]},
        {"id":"reference-root","parent":None,"valid_from":"2026-04-01",
         "until":"2026-10-01","range_mm":["0","100"]},
    ],
    "verified_event": None,
}


def inside(value,bounds):
    l,h=map(F,bounds)
    if l>h:
        raise ValueError("reversed interval")
    return l<=value<=h


def evaluable_interval(at, record):
    low,high=[date.fromisoformat(record[key]) for key in ("valid_from","until")]
    if low>=high:
        raise ValueError("empty date interval")
    return low<=at<high


def assess(package):
    reason=[]
    r=package.get("reading")
    c=package.get("certificate")
    event=package.get("verified_event")
    if not r:
        return "PENDING_EVIDENCE",["reading_missing"],None
    if event is not None:
        if (event.get("gauge")==r.get("gauge") and event.get("verified") is True
            and event.get("kind") in {"confirmed_damage","failed_check"}
            and event.get("id") and event.get("onset")):
            if date.fromisoformat(event["onset"])<=date.fromisoformat(r["at"]):
                return "CONFIRMED_UNUSABLE_IN_FIXTURE", [event["kind"]],None
        else:
            reason.append("event_record_unresolved")
    if not c:
        return "PENDING_EVIDENCE",reason+["certificate_missing"],None
    at=date.fromisoformat(r["at"])
    v,temp=F(r["value_mm"]),F(r["temperature_c"])
    if not c.get("id") or any(r.get(k)!=c.get(k) for k in ("gauge","channel")):
        reason.append("identity_mismatch")
    if not evaluable_interval(at,c):
        reason.append("date_out_of_scope")
    if not inside(v,c["range_mm"]) or not inside(temp,c["temp_c"]):
        reason.append("value_or_environment_out_of_scope")
    chain=package.get("reference_chain",[])
    ids=[ref.get("id") for ref in chain]
    if (not ids or not all(ids) or len(ids)!=len(set(ids))
        or ids!=c.get("reference_ids")):
        reason.append("chain_incomplete_or_wrong_identity")
    else:
        for i,ref in enumerate(chain):
            parent=ids[i+1] if i+1<len(ids) else None
            if ref.get("parent")!=parent or not evaluable_interval(at,ref) or not inside(v,ref["range_mm"]):
                reason.append("chain_scope_or_parent_mismatch")
                break
    if reason:
        return "PENDING_EVIDENCE",reason,None
    error,u=F(c["error_mm"]),F(c["u_expanded_mm"])
    if u<=0:
        raise ValueError("uncertainty must be stated as a positive fixture value")
    y=v-error
    return "REVIEWABLE_IN_FIXTURE_ONLY",[],(y,y-u,y+u)


def fixture(case):
    p=deepcopy(BASE)
    r=p["reading"]
    if case=="wrong_channel":
        r["channel"]="length-B"
    if case=="expired":
        r["at"]=p["certificate"]["until"]
    if case=="out_range":
        r["value_mm"]="30.01"
    if case=="missing_link":
        p["reference_chain"].pop()
    if case in ("damage","future_event","unverified"):
        p["verified_event"]={"id":"event-02","gauge":"gauge-A","kind":"confirmed_damage",
                             "verified":case!="unverified",
                             "onset":"2026-06-20" if case=="future_event" else "2026-06-10"}
    return p


CASES=("reviewable","wrong_channel","expired","out_range","missing_link","damage","future_event","unverified")


class Check(unittest.TestCase):
    def test_manual_correction(self):
        self.assertEqual(assess(fixture("reviewable")),
                         ("REVIEWABLE_IN_FIXTURE_ONLY",[],(F(20),F("19.95"),F("20.05"))))

    def test_bad_or_missing_not_damaged(self):
        for label in ("wrong_channel","expired","out_range","missing_link","unverified"):
            state,reasons,v=assess(fixture(label))
            self.assertEqual(state,"PENDING_EVIDENCE")
            self.assertTrue(reasons)
            self.assertIsNone(v)

    def test_expiry_and_range_end_conventions(self):
        p=fixture("reviewable"); p["reading"]["value_mm"]="30"
        self.assertEqual(assess(p)[0],"REVIEWABLE_IN_FIXTURE_ONLY")
        p["reading"]["at"]="2026-06-30"
        self.assertEqual(assess(p)[0],"REVIEWABLE_IN_FIXTURE_ONLY")
        p["reading"]["at"]="2026-07-01"
        self.assertIn("date_out_of_scope",assess(p)[1])

    def test_damage_time_and_identity(self):
        self.assertEqual(assess(fixture("damage"))[0],"CONFIRMED_UNUSABLE_IN_FIXTURE")
        self.assertEqual(assess(fixture("future_event"))[0],"REVIEWABLE_IN_FIXTURE_ONLY")
        p=fixture("damage"); p["verified_event"]["gauge"]="gauge-Z"
        self.assertEqual(assess(p)[0],"PENDING_EVIDENCE")

    def test_ancestry_order(self):
        p=fixture("reviewable"); p["reference_chain"][0]["parent"]="reference-model"
        self.assertIn("chain_scope_or_parent_mismatch",assess(p)[1])

    def test_uncertainty_required(self):
        p=fixture("reviewable"); p["certificate"]["u_expanded_mm"]="0"
        with self.assertRaises(ValueError):
            assess(p)


if __name__=="__main__":
    argp=argparse.ArgumentParser(description=__doc__)
    argp.add_argument("--test",action="store_true")
    args=argp.parse_args()
    if args.test:
        unittest.main(argv=["gauge_evidence.py"],verbosity=2)
    else:
        for case in CASES:
            status,reasons,vals=assess(fixture(case))
            print(case,status,",".join(reasons), [] if vals is None else [str(v) for v in vals])
