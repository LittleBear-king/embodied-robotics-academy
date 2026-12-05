"""Fictional paired paper comparisons; no people, instruments or services."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

PLAN=tuple("ABCDEFGHIJKL")
# pair identity, proof, tested outcome, comparator outcome, positive sentinel, negative sentinel
ROWS=(
  ("A","matched",1,1,1,0),("B","matched",1,0,1,0),("C","matched",0,1,1,0),
  ("D","control_clock_bad",1,0,1,0),("E","matched",1,0,0,None),("F","matched",1,0,1,0),
  ("G","matched",1,0,1,1),("H","matched",1,None,1,0),("I","matched",None,1,1,0),
  ("J","pair_not_proven",1,0,1,0),("K","matched",0,0,1,0),("L","matched",1,0,None,0),
)

def numerical_bounds(t,c):
    tl,th=(0,1) if t is None else (t,t)
    cl,ch=(0,1) if c is None else (c,c)
    return [tl-ch,th-cl]

def row_view(row):
    tag,proof,t,c,pos,neg=row
    bad=[]
    unknown=[]
    if proof=="control_clock_bad":
        bad.append("control_clock_not_comparable")
    elif proof=="pair_not_proven":
        unknown.append("pair_membership_unproved")
    elif proof!="matched":
        raise ValueError("noncontractual proof")
    if pos is None:
        unknown.append("positive_sentinel_missing")
    elif pos!=1:
        bad.append("positive_sentinel_unexpected")
    if neg is None:
        unknown.append("negative_sentinel_missing")
    elif neg!=0:
        bad.append("negative_sentinel_unexpected")
    grade="blocked" if bad else "pending" if unknown else "qualified"
    local=numerical_bounds(t,c) if grade=="qualified" else None
    return tag,{"status":grade,"reasons":bad,"gaps":unknown,
                "raw_arms":[t,c],"sentinels":[pos,neg],
                "qualified_difference_bounds":local,"planned_difference_bounds":local if local is not None else [-1,1]}

def round_report(rows):
    ids=[r[0] for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(PLAN):
        return {"status":"invalid_manifest","reason":"planned_roster_or_duplicate"}
    if any(not all(x is None or type(x) is int and x in (0,1) for x in r[2:]) for r in rows):
        return {"status":"invalid_manifest","reason":"invalid_binary_outcome"}
    cards={k:d for k,d in map(row_view,rows)}
    classes=Counter(d["status"] for d in cards.values())
    q=[d["qualified_difference_bounds"] for d in cards.values() if d["status"]=="qualified"]
    exact=[l for l,h in q if l==h]
    def mean_floor_ceiling(intervals):
        return None if not intervals else [
            str(F(sum(v[j] for v in intervals),len(intervals))) for j in (0,1)]
    return {"status":"descriptive_ledger","cards":cards,"planned_pairs":len(PLAN),
            "qualification_counts":dict(classes),"qualified_complete_count":len(exact),
            "complete_paired_difference":str(F(sum(exact),len(exact))) if exact else None,
            "qualified_pair_bounds":mean_floor_ceiling(q),
            "all_planned_pair_bounds":mean_floor_ceiling([d["planned_difference_bounds"] for d in cards.values()])}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    report={"scope":"fictional_pairs_no_causal_claim","main":round_report(ROWS),
            "negative_manifest_controls":{
                "duplicated":round_report((*ROWS[:-1],ROWS[0])),
                "dropped":round_report(ROWS[:-1]),
                "nonbinary":round_report((("A","matched",2,1,1,0),*ROWS[1:]))}}
    a.new_dir.mkdir()
    (a.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
