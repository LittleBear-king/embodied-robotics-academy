"""Offline residual risk cards, NOT a deployment approval or execution tool."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest

VERSION="paper-v1"
SCALE="frozen-four"
REQUIRED=("identity","recovery","provenance")
OPTIONAL=("tail",)
CONDITIONAL="parallel"
EXCLUDED="device_io"
ALL=(*REQUIRED,*OPTIONAL,CONDITIONAL,EXCLUDED)
VALID=("PASS","FAIL","INCONCLUSIVE")


@dataclass(frozen=True)
class Witness:
    case: str
    outcome: str
    version: str = VERSION
    scale: str = SCALE


def assess(rows, profile, profile_verified):
    if profile not in ("single","parallel","unknown") or type(profile_verified) is not bool:
        raise ValueError("invalid profile")
    grouped={k:set() for k in ALL}
    ignored={"other_scope":0,"excluded":0,"duplicate":0}
    for w in rows:
        if w.case not in grouped or w.outcome not in VALID:
            raise ValueError("invalid witness")
        if w.version!=VERSION or w.scale!=SCALE:
            ignored["other_scope"]+=1
        elif w.case==EXCLUDED:
            ignored["excluded"]+=1
        elif w in grouped[w.case]:
            ignored["duplicate"]+=1
        else:
            grouped[w.case].add(w)
    conditions=(profile if profile_verified and profile!="unknown" else "unknown")
    required=list(REQUIRED)
    if conditions=="parallel":
        required.append(CONDITIONAL)
    status={}
    for case,records in grouped.items():
        if case==EXCLUDED:
            status[case]="OUT_OF_SCOPE"
        elif case==CONDITIONAL and conditions=="single":
            status[case]="NOT_APPLICABLE"
        elif case==CONDITIONAL and conditions=="unknown":
            status[case]="APPLICABILITY_UNKNOWN"
        elif not records:
            status[case]="UNTESTED"
        elif len(records)>1:
            status[case]="EVIDENCE_CONFLICT"
        else:
            status[case]=next(iter(records)).outcome
    failures=[k for k in required if status[k]=="FAIL"]
    gaps=[k for k in required if status[k] not in ("PASS","FAIL")]
    if conditions=="unknown":
        gaps.append(CONDITIONAL)
    verdict=("BLOCKED_FAIL" if failures else "BLOCKED_OPEN" if gaps
             else "PAPER_SCOPE_VERIFIED")
    counts={v:sum(s==v for s in status.values()) for v in sorted(set(status.values()))}
    return {"verdict":verdict, "case_status":status, "counts":counts,
            "required_failures":failures,"required_gaps":gaps,
            "residual":[k for k in ALL if status[k]!="PASS"],
            "ignored":ignored,"deploy_approved":False}


GREEN=[Witness(k,"PASS") for k in REQUIRED]


def report():
    return {
      "single_verified":assess(GREEN,"single",True),
      "single_unverified":assess(GREEN,"single",False),
      "parallel_uncovered":assess(GREEN,"parallel",True),
      "parallel_verified":assess(GREEN+[Witness("parallel","PASS")],"parallel",True),
      "partial_plus_failure":assess([GREEN[0],Witness("recovery","FAIL")],"single",True),
      "stale_and_ambiguous":assess([replace(GREEN[0],version="old"),GREEN[1],
        Witness("recovery","FAIL"),Witness("provenance","INCONCLUSIVE")],"single",True),
      "optional_fail_and_excluded_claim":assess(GREEN+[Witness("tail","FAIL"),Witness("device_io","PASS"),
          GREEN[0]],"single",True),
    }


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual(r["single_verified"]["verdict"],"PAPER_SCOPE_VERIFIED")
        self.assertEqual(r["single_verified"]["case_status"]["parallel"],"NOT_APPLICABLE")
        self.assertEqual(r["single_unverified"]["case_status"]["parallel"],"APPLICABILITY_UNKNOWN")
        self.assertEqual(r["parallel_uncovered"]["case_status"]["parallel"],"UNTESTED")
        self.assertEqual(r["parallel_verified"]["verdict"],"PAPER_SCOPE_VERIFIED")
        self.assertEqual(r["partial_plus_failure"]["verdict"],"BLOCKED_FAIL")
        self.assertEqual(r["stale_and_ambiguous"]["case_status"]["recovery"],"EVIDENCE_CONFLICT")
        self.assertEqual(r["stale_and_ambiguous"]["case_status"]["provenance"],"INCONCLUSIVE")
        d=r["optional_fail_and_excluded_claim"]
        self.assertEqual(d["verdict"],"PAPER_SCOPE_VERIFIED")
        self.assertEqual(d["case_status"]["device_io"],"OUT_OF_SCOPE")
        self.assertEqual(d["ignored"],{"other_scope":0,"excluded":1,"duplicate":1})
        self.assertTrue(all(not p["deploy_approved"] for p in r.values()))

    def test_independent_coverage_card_grid(self):
        states=("PASS","FAIL","INCONCLUSIVE",None)
        for vals,(profile,verified) in product(product(states,repeat=4),
                (("single",True),("single",False),("parallel",True),("unknown",False))):
            mapping=dict(zip((*REQUIRED,CONDITIONAL),vals))
            needed=(*REQUIRED,CONDITIONAL) if profile=="parallel" else REQUIRED
            seq=[mapping[k] for k in needed]
            target=("BLOCKED_FAIL" if "FAIL" in seq else "PAPER_SCOPE_VERIFIED"
                    if all(v=="PASS" for v in seq) and verified else "BLOCKED_OPEN")
            out=assess([Witness(k,v) for k,v in mapping.items() if v],profile,verified)
            self.assertEqual(out["verdict"],target)
            self.assertEqual(sum(out["counts"].values()),len(ALL))

    def test_receipts_are_order_invariant(self):
        rows=GREEN+[replace(GREEN[1],version="old"),Witness("provenance","FAIL")]
        expected=assess(rows,"single",True)
        for order in permutations(rows):
            self.assertEqual(assess(order,"single",True),expected)

    def test_reject_manufactured_status(self):
        for rows in ([Witness("parallel","NOT_APPLICABLE")],[Witness("unknown","PASS")]):
            with self.assertRaises(ValueError):
                assess(rows,"single",True)
        with self.assertRaises(ValueError):
            assess([],"single",1)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
