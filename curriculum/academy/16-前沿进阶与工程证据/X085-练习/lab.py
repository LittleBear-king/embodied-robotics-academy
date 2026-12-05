"""Only fictional deadline cards. Named alternate rules are intentionally false."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json
from pathlib import Path

PLAN=("A","B")
BOUND=5
EPOCH="q"
FAULTS=("strict_cutoff","arrival_is_effective","acceptance_is_delivery","missing_is_failure",
        "ignore_epoch","shrink_denominator","last_duplicate_wins","swap_attribution")

def row(tag,lo,hi,stage="delivered",epoch=EPOCH,arrival=None):
    return tag,epoch,stage,(lo,hi),(lo,hi) if arrival is None else arrival

CASES={
    "simple":(row("A",1,2),row("B",2,3)),
    "boundary":(row("A",5,5),row("B",6,7)),
    "late_receipt":(row("A",1,2,arrival=(7,8)),row("B",6,7)),
    "not_delivered":(row("A",1,2,stage="accepted"),row("B",2,3)),
    "lost_row":(row("A",1,2),),
    "wrong_epoch":(row("A",1,2,epoch="q-old"),row("B",2,3)),
    "duplicate":(row("A",1,2,stage="accepted"),row("A",2,3),row("B",3,4)),
    "ambiguous_cut":(row("A",4,6),row("B",6,7)),
    "explicit_rejected":(row("A",1,2,stage="rejected"),row("B",3,4)),
    "out_of_scope":(row("A",1,2),row("B",2,3),row("X",2,3)),
    "malformed":(row("A",3,2),row("B",2,3)),
}

def deadline(span,strict=False):
    lo,hi=span
    if (hi<BOUND if strict else hi<=BOUND):
        return ["hit","delivered_on_time"]
    if (lo>=BOUND if strict else lo>BOUND):
        return ["miss","delivered_late"]
    return ["unknown","deadline_boundary_unresolved"]

def summarize(rows, fault=None):
    by={}
    for tag,epoch,stage,event,arrival in rows:
        if tag not in PLAN:
            return {"status":"invalid","reason":"unplanned_identity"}
        if tag in by and fault!="last_duplicate_wins":
            return {"status":"invalid","reason":"duplicate_identity"}
        if event[0]>event[1] or arrival[0]>arrival[1]:
            return {"status":"invalid","reason":"invalid_interval"}
        by[tag]=(epoch,stage,event,arrival)
    details={}
    for tag in PLAN:
        if tag not in by:
            details[tag]=["miss","no_record"] if fault=="missing_is_failure" else ["unknown","no_record"]
            continue
        epoch,stage,event,arrival=by[tag]
        if epoch!=EPOCH and fault!="ignore_epoch":
            details[tag]=["unknown","epoch_mismatch"]
        elif stage=="rejected":
            details[tag]=["miss","explicit_rejection"]
        elif stage=="delivered" or stage=="accepted" and fault=="acceptance_is_delivery":
            details[tag]=deadline(arrival if fault=="arrival_is_effective" else event,
                                  strict=fault=="strict_cutoff")
        else:
            details[tag]=["unknown","accepted_without_delivery"]
    if fault=="swap_attribution":
        details["A"],details["B"]=details["B"],details["A"]
    n=len(by) if fault=="shrink_denominator" else len(PLAN)
    counts={x:sum(v[0]==x for v in details.values()) for x in ("hit","miss","unknown")}
    # The denominator-only mutant bears the instructive broken ledger; no silent repair.
    return {"status":"paper_only","planned_count":n,"counts":counts,"details":details,
            "planned_bounds":[str(F(counts["hit"],n)),str(F(counts["hit"]+counts["unknown"],n))]}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",required=True,type=Path)
    a=p.parse_args()
    baseline={k:summarize(v) for k,v in CASES.items()}
    def without_details(card):
        return {k:v for k,v in card.items() if k!="details"}
    sensitivity={}
    for fault in FAULTS:
        trial={k:summarize(v,fault) for k,v in CASES.items()}
        sensitivity[fault]={"detailed":[k for k in sorted(CASES) if baseline[k]!=trial[k]],
                            "aggregate_only":[k for k in sorted(CASES)
                                              if without_details(baseline[k])!=without_details(trial[k])]}
    report={"scope":"fictional_evaluator_under_test_no_system","reference":baseline,
            "intentional_rule_changes":sensitivity}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
