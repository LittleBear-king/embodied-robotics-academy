"""Offline audit of paper-only synthetic recruitment and scores."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json
from pathlib import Path

# target, in frame, invited, enrolled, scored, successes
TARGET={"ordinary":60,"challenging":40}
CARDS={
    "A":{"ordinary":(60,50,20,12,10,9),"challenging":(40,27,25,22,20,8)},
    "B":{"ordinary":(60,50,24,22,20,16),"challenging":(40,27,15,11,10,2)},
    "sparse":{"ordinary":(60,50,35,31,29,23),"challenging":(40,27,5,1,1,1)},
    "never_covered":{"ordinary":(60,50,25,22,20,16),"challenging":(40,0,0,0,0,0)},
    "scoring_gap":{"ordinary":(60,50,25,22,20,16),"challenging":(40,27,5,5,0,0)},
    "census":{"ordinary":(60,60,60,60,60,54),"challenging":(40,40,40,40,40,16)},
    "invalid":{"ordinary":(60,50,25,22,20,16),"challenging":(40,27,5,4,6,1)},
}

def ratio(a,b):
    return str(F(a,b)) if b else None

def bound(k,n,d):
    return [ratio(k,d),ratio(k+d-n,d)] if d else None

def audit(card):
    if set(card)!=set(TARGET):
        return {"status":"invalid","reason":"strata_scope"}
    for h,row in card.items():
        if row[0]!=TARGET[h] or min(row)<0 or any(a<b for a,b in zip(row,row[1:])):
            return {"status":"invalid","reason":"population_chain:"+h}
    D,frame,i,r,n,k=map(sum,zip(*card.values()))
    strata={}
    for h,(size,covered,invite,enroll,scored,yes) in card.items():
        support=("absent_frame" if not covered else "no_score" if not scored
                 else "singleton" if scored==1 else "observed")
        strata[h]={"counts":[size,covered,invite,enroll,scored,yes],
                   "observed_rate":ratio(yes,scored),"support":support}
    have_all=all(v[4] for v in card.values())
    std=sum(F(v[0],D)*F(v[5],v[4]) for v in card.values()) if have_all else None
    w2=sum(v[4]*F(v[0],v[4])**2 for v in card.values()) if have_all else None
    return {"status":"arithmetic_only","counts":[D,frame,i,r,n,k],"strata":strata,
            "crude_observed":ratio(k,n),"standardized_if_exchangeable":None if std is None else str(std),
            "weight_only_ess":None if w2 is None else str(F(D*D)/w2),
            "bounds":{"target":bound(k,n,D),"frame":bound(k,n,frame),
                      "invited":bound(k,n,i),"enrolled":bound(k,n,r)}}

def compare(a,b):
    crude=F(a["crude_observed"])-F(b["crude_observed"])
    standardized=F(a["standardized_if_exchangeable"])-F(b["standardized_if_exchangeable"])
    lo,hi=map(F,a["bounds"]["target"])
    other_lo,other_hi=map(F,b["bounds"]["target"])
    return {"crude_A_minus_B":str(crude),"standardized_A_minus_B":str(standardized),
            "target_difference_bounds_no_joint_constraints":[str(lo-other_hi),str(hi-other_lo)]}

def design_demo():
    # Select exactly one of two abstract objects; only the second has outcome 1.
    terms=((F(3,4),0),(F(1,4),1))
    estimators=[F(y)/(2*pi) for pi,y in terms]
    return {"draw_probabilities":[str(p) for p,_ in terms],
            "target_mean":"1/2","ht_estimates":list(map(str,estimators)),
            "mean_ht":str(sum(t[0]*z for t,z in zip(terms,estimators))),
            "mean_unweighted":str(sum(pi*y for pi,y in terms))}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    result={k:audit(v) for k,v in CARDS.items()}
    report={"scope":"synthetic_cards_no_participants","cards":result,
            "comparison":compare(result["A"],result["B"]),"design_demo":design_demo()}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
