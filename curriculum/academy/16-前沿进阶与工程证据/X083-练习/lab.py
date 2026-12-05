"""A fictional paper-display inverse problem; no device, service, or real data."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path

HYPOTHESES=("gain_two","held_two","offset_one","stale_one")
# paper-only current and previous marks plus the hypothetical cost to inspect.
PROBES={"repeat":(1,2,1),"ramp_other":(2,3,1),"ramp_third":(3,4,1),
        "flat_two":(2,2,2),"step_zero":(0,3,4)}
MENU=("repeat","ramp_other","flat_two","step_zero")
INITIAL=("repeat","same_identity",(2,2))
NEIGHBOR=("ramp_other","same_identity",(3,3))
CARDS={
    "one_mark":(INITIAL,),
    "longer_ramp":(INITIAL,NEIGHBOR,("ramp_third","same_identity",(4,4))),
    "flat_selected_stale":(INITIAL,NEIGHBOR,("flat_two","same_identity",(2,2))),
    "flat_selected_offset":(INITIAL,NEIGHBOR,("flat_two","same_identity",(3,3))),
    "wide_step":(INITIAL,("step_zero","same_identity",(2,3))),
    "unjoined_flat":(INITIAL,NEIGHBOR,("flat_two","identity_unproved",(2,2))),
    "contradiction":(INITIAL,("step_zero","same_identity",(10,10))),
    "step_selected_gain":(INITIAL,("step_zero","same_identity",(0,0))),
    "missing_response":(INITIAL,NEIGHBOR,("flat_two","same_identity",None)),
}

def predict(which,current,prev):
    return {"gain_two":2*current,"held_two":2,
            "offset_one":current+1,"stale_one":prev}[which]

def audit(rows):
    viable=set(HYPOTHESES)
    steps=[]
    for name,identity,window in rows:
        c,p,_=PROBES[name]
        preds={hyp:predict(hyp,c,p) for hyp in HYPOTHESES}
        if identity!="same_identity":
            note="unjoined_identity"
        elif window is None:
            note="missing_result"
        else:
            lo,hi=window
            if lo>hi:
                raise ValueError("invalid observation interval")
            viable.intersection_update(k for k,v in preds.items() if lo<=v<=hi)
            note="compared"
        steps.append({"probe":name,"state":note,"predictions":preds,"survivors":sorted(viable)})
    status=("none_in_finite_family" if not viable else
            "one_in_finite_family" if len(viable)==1 else "multiple_in_finite_family")
    return {"status":status,"survivors":sorted(viable),"steps":steps}

def pick(hypotheses, ceiling):
    ranks=[]
    for name in MENU:
        here,prev,cost=PROBES[name]
        if cost>ceiling or len(hypotheses)<2:
            continue
        buckets=defaultdict(list)
        for h in hypotheses:
            buckets[predict(h,here,prev)].append(h)
        worst=max(map(len,buckets.values()))
        ranks.append((worst,cost,name,{str(x):sorted(v) for x,v in buckets.items()}))
    ranks.sort(key=lambda t:t[:3])
    return [{"probe":name,"cost":cost,"worst_remaining":worst,"partitions":buckets}
            for worst,cost,name,buckets in ranks]

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    cards={k:audit(v) for k,v in CARDS.items()}
    plan={"all_budget_two":pick(HYPOTHESES,2),
          "all_budget_four":pick(HYPOTHESES,4),
          "ramp_budget_four":pick(cards["longer_ramp"]["survivors"],4)}
    report={"scope":"paper_display_only","model_boundary":"one_fixed_rule_of_four_no_real_diagnosis",
            "cards":cards,"paper_probe_order":plan}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
