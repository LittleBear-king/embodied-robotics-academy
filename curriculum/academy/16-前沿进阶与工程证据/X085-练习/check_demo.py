"""Paper oracle independent from evaluator functions and mutation logic."""
import json
from pathlib import Path
import sys

def need(ok, msg):
    if not ok:
        raise SystemExit(msg)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="fictional_evaluator_under_test_no_system","scope")
h=["hit","delivered_on_time"]; l=["miss","delivered_late"]
a=["unknown","accepted_without_delivery"]; m=["unknown","no_record"]
x=["unknown","epoch_mismatch"]; u=["unknown","deadline_boundary_unresolved"]
j=["miss","explicit_rejection"]
p={
    "simple":(h,h,2,0,0,["1","1"]),
    "boundary":(h,l,1,1,0,["1/2","1/2"]),
    "late_receipt":(h,l,1,1,0,["1/2","1/2"]),
    "not_delivered":(a,h,1,0,1,["1/2","1"]),
    "lost_row":(h,m,1,0,1,["1/2","1"]),
    "wrong_epoch":(x,h,1,0,1,["1/2","1"]),
    "ambiguous_cut":(u,l,0,1,1,["0","1/2"]),
    "explicit_rejected":(j,h,1,1,0,["1/2","1/2"]),
}
bad={"duplicate":"duplicate_identity","out_of_scope":"unplanned_identity","malformed":"invalid_interval"}
base=r["reference"]
need(set(base)==set(p)|set(bad),"fixture ids")
for k,(aa,b,hit,miss,unknown,bounds) in p.items():
    need(base[k]=={"status":"paper_only","planned_count":2,"counts":{"hit":hit,"miss":miss,"unknown":unknown},
                   "details":{"A":aa,"B":b},"planned_bounds":bounds},k)
for k,v in bad.items():
    need(base[k]=={"status":"invalid","reason":v},k)
target={"strict_cutoff":"boundary","arrival_is_effective":"late_receipt","acceptance_is_delivery":"not_delivered",
        "missing_is_failure":"lost_row","ignore_epoch":"wrong_epoch","shrink_denominator":"lost_row",
        "last_duplicate_wins":"duplicate"}
audit=r["intentional_rule_changes"]
need(set(audit)==set(target)|{"swap_attribution"},"fault catalogue")
for k,v in target.items():
    need(audit[k]=={"detailed":[v],"aggregate_only":[v]},k)
need(audit["swap_attribution"]=={"aggregate_only":[],"detailed":[
    "ambiguous_cut","boundary","explicit_rejected","late_receipt","lost_row","not_delivered","wrong_epoch"]},
    "attribution hides behind exact same count")
print("11 pencil fixtures; 8 deliberate rule changes; 7 visible in aggregates")
