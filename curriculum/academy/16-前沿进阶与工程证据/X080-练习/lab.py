"""Pure paper blind-trial handoff. All artifacts, people, cases and events fictional."""
from argparse import ArgumentParser
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROSTER=("T1","T2","T3","T4","T5")
PACKAGE={"round":"R80-paper","candidate":"paper-k2","judge":"end-only-v1",
         "rule":"at-least-3-of-5","holdout":"h-80a","planned":list(ROSTER)}
ROLES={"maker":"p1","custodian":"p2","assessor":"p3"}
G=[("T1",1),("T2",1),("T3",1),("T4",0),("T5",None)]
EVENTS=((1,"p2","freeze",PACKAGE),(2,"p1","preflight","synthetic_schema_only"),
        (4,"p2","open","h-80a"),(5,"p3","score",G),
        (6,"p2","publish_summary",None),(7,"p2","unblind_alias",None))

CARDS={
    "clean":(ROLES,EVENTS,True,()),
    "developer_early_labels":(ROLES,EVENTS[:2]+((3,"p1","view_labels",None),)+EVENTS[2:],True,()),
    "role_collision":({**ROLES,"assessor":"p1"},EVENTS,True,()),
    "frozen_bytes_changed":(ROLES,((1,"p2","freeze",{**PACKAGE,"judge":"first-touch-v2"}),)+EVENTS[1:],True,()),
    "silently_dropped_case":(ROLES,EVENTS[:3]+((5,"p3","score",G[:-1]),)+EVENTS[4:],True,()),
    "counts_once_not_twice":(ROLES,EVENTS[:3]+((5,"p3","score",G[:-1]+[G[0]]),)+EVENTS[4:],True,()),
    "shadow_feedback_and_gap":(ROLES,EVENTS[:2]+((3,"p1","numeric_feedback",None),)+EVENTS[2:],False,()),
    "incomplete_audit":(ROLES,EVENTS,False,()),
    "authorized_abort":(ROLES,EVENTS[:2]+((3,"p2","abort_before_open","schema_transport_broken"),),True,()),
    "prior_exposure":(ROLES,EVENTS,True,("h-80a",)),
    "opened_not_finished":(ROLES,EVENTS[:3],True,()),
    "summary_before_scores":(ROLES,EVENTS[:3]+((5,"p2","publish_summary",None),),True,()),
    "valid_uncertain":(ROLES,EVENTS[:3]+((5,"p3","score",G[:2]+[("T3",None),("T4",0),("T5",None)]),)+EVENTS[4:],True,()),
    "valid_failure":(ROLES,EVENTS[:3]+((5,"p3","score",[("T1",1),("T2",0),("T3",0),("T4",0),("T5",None)]),)+EVENTS[4:],True,()),
}

def digest(payload):
    b=json.dumps(payload,ensure_ascii=True,separators=(",",":"),sort_keys=True).encode("ascii")
    return hashlib.sha256(b).hexdigest()

def score_summary(rows):
    ids=[i for i,_ in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(ROSTER):
        return None
    values=[v for _,v in rows]
    if any(v is not None and (type(v) is not int or v not in (0,1)) for v in values):
        return None
    p=values.count(1); u=values.count(None); n=len(ROSTER)
    return {"planned":n,"success":p,"failure":n-p-u,"unresolved":u,
            "fraction_bounds":[str(F(p,n)),str(F(p+u,n))],
            "gate":"pass" if p>=3 else "fail" if p+u<3 else "unknown"}

def assess(card):
    roles,events,complete,seen_holdouts=card
    maker,custodian,assessor=(roles[k] for k in ("maker","custodian","assessor"))
    issues=set()
    gaps=set()
    if len(set(roles.values()))!=3:
        issues.add("role_collision")
    if PACKAGE["holdout"] in seen_holdouts:
        issues.add("holdout_previously_exposed")
    if not complete:
        gaps.add("access_witness_incomplete")
    phase="draft"
    last=-1
    snap=None
    score=None
    for t,actor,kind,value in events:
        if t<=last:
            issues.add("order_not_verified")
        last=t
        if kind=="freeze" and phase=="draft" and actor==custodian:
            snap=digest(value)
            if snap!=digest(PACKAGE):
                issues.add("freeze_manifest_mismatch")
            phase="frozen"
        elif kind=="preflight" and phase=="frozen" and actor==maker and value=="synthetic_schema_only":
            continue
        elif kind=="open" and phase=="frozen" and actor==custodian and value==PACKAGE["holdout"]:
            phase="open"
        elif kind=="score" and phase=="open" and actor==assessor:
            score=score_summary(value)
            if score is None:
                issues.add("score_roster_or_value_invalid")
            phase="scored"
        elif kind=="publish_summary" and phase=="scored" and actor==custodian:
            phase="sealed"
        elif kind=="unblind_alias" and phase=="sealed" and actor==custodian:
            phase="unblinded"
        elif kind=="abort_before_open" and phase=="frozen" and actor==custodian and value=="schema_transport_broken":
            phase="aborted"
        elif kind=="view_labels" and actor==maker:
            issues.add("maker_label_exposure")
        elif kind=="numeric_feedback" and actor==maker:
            issues.add("maker_numeric_feedback")
        else:
            issues.add("invalid_transition:"+kind)
    if phase not in {"sealed","unblinded","aborted"} and not issues:
        gaps.add("handoff_not_closed")
    status="invalid" if issues else "unknown" if gaps else "aborted" if phase=="aborted" else "sealed_on_paper"
    return {"status":status,"phase":phase,"issues":sorted(issues),"gaps":sorted(gaps),
            "frozen_digest":snap,"descriptive_scores":score,
            "primary_claim_allowed":status=="sealed_on_paper" and score is not None}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"scope":"fictional_paper_handoff_not_authentication","expected_digest":digest(PACKAGE),
            "cases":{k:assess(v) for k,v in CARDS.items()}}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
