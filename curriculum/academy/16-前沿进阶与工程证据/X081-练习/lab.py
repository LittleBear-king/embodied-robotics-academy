"""Invert literal, fictional summary cells; no source data, models or systems."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

AGG=("micro_observed","macro_observed","micro_planned","macro_planned")
TIES=("even","up")
METHODS=tuple(f"{a}:{t}" for a,t in product(AGG,TIES))
# A group row holds planned, observed, and inclusive bounds on its success count.
FLAT=((4,4,3,3),(4,4,1,1))
PROBE=((4,2,2,2),(8,6,3,3))
CENSORED=((4,2,0,2),(8,6,3,3))
ZERO=((4,0,0,0),(4,2,1,1))
CARDS={
   "symmetric_only":(("flat",FLAT,2,"0.50"),),
   "discriminating_probe":(("flat",FLAT,2,"0.50"),("probe",PROBE,2,"0.62")),
   "coarse_precision":(("flat",FLAT,1,"0.5"),("probe",PROBE,1,"0.6")),
   "unknown_subcount":(("censored",CENSORED,2,"0.62"),),
   "different_reports_same_method_assumed":(("one",PROBE,2,"0.62"),("two",PROBE,2,"0.63")),
   "empty_observed_group":(("zero",ZERO,2,"0.50"),),
   "planned_denominator_probe":(("probe",PROBE,2,"0.42"),),
   "outside_hypothesis_family":(("probe",PROBE,2,"0.99"),),
}

def display(z,digits,mode):
    scale=10**digits
    d,r=divmod(z.numerator*scale,z.denominator)
    if 2*r>z.denominator or (2*r==z.denominator and (mode=="up" or d%2)):
        d+=1
    if not digits:
        return str(d)
    return f"{d//scale}.{d%scale:0{digits}d}"

def grid(groups):
    domains=[]
    for planned,seen,lo,hi in groups:
        if not 0<=lo<=hi<=seen<=planned or planned<=0:
            raise ValueError("invalid_group_counts")
        domains.append(range(lo,hi+1))
    if not domains:
        raise ValueError("empty_group_table")
    return list(product(*domains))

def aggregate(groups,success,choice):
    mode,scope=choice.split("_")
    k=0 if scope=="planned" else 1
    denominators=[row[k] for row in groups]
    if mode=="micro":
        d=sum(denominators)
        return F(sum(success),d) if d else None
    if any(d==0 for d in denominators):
        return None
    return sum(F(n,d) for n,d in zip(success,denominators))/len(groups)

def explain(card):
    if len(set(n for n,*_ in card))!=len(card):
        return {"status":"invalid_manifest","reason":"duplicate_observation"}
    retained_possible=set(METHODS)
    retained_robust=set(METHODS)
    details={}
    for label,groups,digits,reported in card:
        worlds=grid(groups)
        choices={}
        possible=set()
        robust=set()
        for agg,tie in product(AGG,TIES):
            name=f"{agg}:{tie}"
            images=[]
            support=[]
            for w in worlds:
                v=aggregate(groups,w,agg)
                output=None if v is None else display(v,digits,tie)
                images.append(output)
                if output==reported:
                    support.append(list(w))
            if support:
                possible.add(name)
            if len(support)==len(worlds):
                robust.add(name)
            choices[name]={"possible_displays":sorted(set(x for x in images if x is not None)),
                           "undefined_worlds":images.count(None),"matching_counts":support}
        retained_possible&=possible
        retained_robust&=robust
        details[label]={"world_count":len(worlds),"reported":reported,"methods":choices}
    size=len(retained_possible)
    status=("no_method_within_family" if size==0 else
            "one_candidate_within_family" if size==1 else "multiple_candidates")
    return {"status":status,"possible_methods":sorted(retained_possible),
            "robust_over_all_latent_counts":sorted(retained_robust),"observations":details}

def rounding_order():
    v=(F(251,1000),F(201,1000))
    exact=sum(v)/2
    early=tuple(display(x,1,"up") for x in v)
    return {"late_round":display(exact,1,"up"),"early_then_average_then_round":
            display(sum(map(F,early))/2,1,"up"),"per_group_early":list(early)}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"scope":"fictional_positive_proportion_tables",
            "assumption":"same_method_each_card_independent_latent_rows_known_precision",
            "cards":{k:explain(v) for k,v in CARDS.items()},"rounding_order":rounding_order()}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
