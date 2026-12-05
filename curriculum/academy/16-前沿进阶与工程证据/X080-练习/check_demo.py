"""A fixed pencil-check table independent of the state-machine implementation."""
import json
from pathlib import Path
import sys

def need(test,why):
    if not test:
        raise SystemExit(why)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
d="e4f66a1d5c9dae7be33d84b5998f4c1593ea2e888648ca7038bd5a8af6a0860b"
need(r["scope"]=="fictional_paper_handoff_not_authentication" and r["expected_digest"]==d,"scope")
ok="sealed_on_paper"
valid=(ok,"unblinded",[],[],True)
s=["access_witness_incomplete"]
ro=["score_roster_or_value_invalid"]
p={
    "clean":valid,
    "developer_early_labels":("invalid","unblinded",["maker_label_exposure"],[],False),
    "role_collision":("invalid","open",["invalid_transition:publish_summary","invalid_transition:score",
                          "invalid_transition:unblind_alias","role_collision"],[],False),
    "frozen_bytes_changed":("invalid","unblinded",["freeze_manifest_mismatch"],[],False),
    "silently_dropped_case":("invalid","unblinded",ro,[],False),
    "counts_once_not_twice":("invalid","unblinded",ro,[],False),
    "shadow_feedback_and_gap":("invalid","unblinded",["maker_numeric_feedback"],s,False),
    "incomplete_audit":("unknown","unblinded",[],s,False),
    "authorized_abort":("aborted","aborted",[],[],False),
    "prior_exposure":("invalid","unblinded",["holdout_previously_exposed"],[],False),
    "opened_not_finished":("unknown","open",[],["handoff_not_closed"],False),
    "summary_before_scores":("invalid","open",["invalid_transition:publish_summary"],[],False),
    "valid_uncertain":valid,
    "valid_failure":valid,
}
need(set(r["cases"])==set(p),"case identities")
fields=("status","phase","issues","gaps","primary_claim_allowed")
for k,v in p.items():
    got=r["cases"][k]
    need(tuple(got[key] for key in fields)==v,k)
    need((got["frozen_digest"]==d)==(k!="frozen_bytes_changed"),k+" digest relation")

def score(p,f,u,l,h,g):
    return {"planned":5,"success":p,"failure":f,"unresolved":u,"fraction_bounds":[l,h],"gate":g}
pass_row=score(3,1,1,"3/5","4/5","pass")
scores={
    "clean":pass_row,"developer_early_labels":pass_row,"frozen_bytes_changed":pass_row,
    "shadow_feedback_and_gap":pass_row,"incomplete_audit":pass_row,"prior_exposure":pass_row,
    "valid_uncertain":score(2,1,2,"2/5","4/5","unknown"),
    "valid_failure":score(1,3,1,"1/5","2/5","fail"),
}
for k in p:
    need(r["cases"][k]["descriptive_scores"]==scores.get(k),k+" arithmetic or none")
print("independent pencil ledger: 14 handoffs; three sealed claims with pass/unknown/fail")
