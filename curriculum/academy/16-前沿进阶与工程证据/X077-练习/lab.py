"""Offline symbolic time windows and label provenance; no people, images or robotics."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json
from pathlib import Path

YES=(("paper-a",True,1),("paper-b",True,1))
NO=(("paper-a",True,0),("paper-b",True,0))
# outcome interval, recorded endpoint, evidence kind, effective interval, arrival, comparable, reviews
CARDS={
    "no_guidance":((8,9),1,"certified_absent",None,None,True,YES),
    "arrives_late_effective_early":((8,9),1,"effective",(3,4),(11,12),True,YES),
    "after_terminal":((8,9),1,"effective",(12,13),(13,14),True,YES),
    "touch_is_uncertain":((8,9),1,"effective",(7,8),(9,10),True,YES),
    "intent_only":((8,9),1,"intent",None,(3,4),True,YES),
    "same_source_copies":((8,9),1,"certified_absent",None,None,True,
                         (("paper-a",True,1),("paper-a",True,1))),
    "disagreement":((8,9),1,"certified_absent",None,None,True,
                    (("paper-a",True,1),("paper-b",True,0))),
    "no_terminal_witness":(None,None,"effective",(3,4),(5,6),True,YES),
    "informed_ratings_only":((8,9),1,"certified_absent",None,None,True,
                            (("paper-a",False,1),("paper-b",False,1))),
    "pretrial_carry":((8,9),1,"effective",(-2,-1),(0,1),True,YES),
    "unmapped_clock":((8,9),1,"effective",(2,3),(4,5),False,YES),
    "assisted_failure":((8,9),0,"effective",(3,4),(5,6),True,NO),
    "absence_not_certified":((8,9),1,"unrecorded",None,None,True,YES),
    "contradictory_same_source":((8,9),1,"certified_absent",None,None,True,
                                 (("paper-a",True,1),("paper-a",True,0),("paper-b",True,1))),
}

def time_status(out,kind,effective,comparable):
    if out is None:
        return "missing_outcome_time"
    if kind=="certified_absent":
        return "no_prior_guidance"
    if kind!="effective" or effective is None:
        return "unresolved_exposure"
    if not comparable:
        return "incomparable_time"
    a,b=effective
    lo,hi=out
    if a>hi:
        return "after_outcome"
    if a<0:
        return "carry_unresolved"
    if b<lo:
        return "during_before_outcome"
    return "order_unresolved"

def review(rows,truth):
    blind={}
    for source,blind_to_guidance,y in rows:
        if blind_to_guidance:
            blind.setdefault(source,set()).add(y)
    if any(len(values)>1 for values in blind.values()):
        return "same_source_conflict",len(blind)
    if len(blind)<2:
        return "insufficient_independent_blind",len(blind)
    votes=set().union(*blind.values())
    if len(votes)>1 or (truth is not None and votes!={truth}):
        return "disagreement",len(blind)
    if truth is None:
        return "missing_endpoint_witness",len(blind)
    return "corroborated",len(blind)

def label(row):
    terminal,truth,kind,event,arrival,clock,ratings=row
    exposure=time_status(terminal,kind,event,clock)
    verdict,sources=review(ratings,truth)
    eligible=("unassisted_descriptive" if exposure in {"no_prior_guidance","after_outcome"}
              else "assisted_descriptive" if exposure=="during_before_outcome" else None)
    if verdict!="corroborated":
        eligible=None
    return {"terminal_value":truth,"terminal_interval":terminal,"effective_interval":event,
            "arrival_for_diagnostics_only":arrival,"exposure":exposure,
            "review":verdict,"blind_sources":sources,"eligible":eligible}

def arithmetic_demo():
    # ordinary and hard, each with (unassisted successes,total, assisted successes,total)
    rows=((7,8,2,2),(0,2,4,8))
    a,b,c,d=map(sum,zip(*rows))
    mean0=sum(F(y,nt) for y,nt,_,_ in rows)/2
    mean1=sum(F(y,nt) for _,_,y,nt in rows)/2
    n=b+d
    return {"observed_assisted_minus_unassisted":str(F(c,d)-F(a,b)),
            "standardized_descriptive_half_each":str(mean1-mean0),
            "finite_potential_difference_bounds":[str(F(c-a-d,n)),str(F(c+b-a,n))],
            "observed_counts":[a,b,c,d]}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"scope":"symbolic_cards_only","cards":{k:label(v) for k,v in CARDS.items()},
            "selection_example":arithmetic_demo()}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
