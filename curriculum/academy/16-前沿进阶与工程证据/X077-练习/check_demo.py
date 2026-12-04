"""Pencil-table verifier; imports no label generator."""
import json
from pathlib import Path
import sys

def need(test,msg):
    if not test:
        raise SystemExit(msg)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="symbolic_cards_only","scope")
u,a="unassisted_descriptive","assisted_descriptive"
c="corroborated"
p={
    "no_guidance":(1,"no_prior_guidance",c,2,u),
    "arrives_late_effective_early":(1,"during_before_outcome",c,2,a),
    "after_terminal":(1,"after_outcome",c,2,u),
    "touch_is_uncertain":(1,"order_unresolved",c,2,None),
    "intent_only":(1,"unresolved_exposure",c,2,None),
    "same_source_copies":(1,"no_prior_guidance","insufficient_independent_blind",1,None),
    "disagreement":(1,"no_prior_guidance","disagreement",2,None),
    "no_terminal_witness":(None,"missing_outcome_time","missing_endpoint_witness",2,None),
    "informed_ratings_only":(1,"no_prior_guidance","insufficient_independent_blind",0,None),
    "pretrial_carry":(1,"carry_unresolved",c,2,None),
    "unmapped_clock":(1,"incomparable_time",c,2,None),
    "assisted_failure":(0,"during_before_outcome",c,2,a),
    "absence_not_certified":(1,"unresolved_exposure",c,2,None),
    "contradictory_same_source":(1,"no_prior_guidance","same_source_conflict",2,None),
}
need(set(r["cards"])==set(p),"cards")
cols=("terminal_value","exposure","review","blind_sources","eligible")
for k,want in p.items():
    need(tuple(r["cards"][k][field] for field in cols)==want,k)
d=r["cards"]["arrives_late_effective_early"]
need((d["terminal_interval"],d["effective_interval"],d["arrival_for_diagnostics_only"])
     ==([8,9],[3,4],[11,12]),"timing paper witness")
need(r["selection_example"]=={"observed_assisted_minus_unassisted":"-1/10",
        "standardized_descriptive_half_each":"5/16",
        "finite_potential_difference_bounds":["-11/20","9/20"],"observed_counts":[7,10,6,10]},
     "separate comparison card")
print("pencil audit: 14 labels and exact descriptive/causal-bound contrast")
