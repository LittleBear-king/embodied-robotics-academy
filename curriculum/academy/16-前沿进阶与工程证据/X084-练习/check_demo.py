"""Independent one-page pencil audit, no import from the numerical engine."""
import json
from pathlib import Path
import sys

def need(ok,why):
    if not ok:
        raise SystemExit(why)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="fictional_pairs_no_causal_claim","scope")
m=r["main"]
need((m["planned_pairs"],m["qualification_counts"],m["qualified_complete_count"])==
     (12,{"qualified":7,"blocked":3,"pending":2},5),"denominators")
need((m["complete_paired_difference"],m["qualified_pair_bounds"],m["all_planned_pair_bounds"])==
     ("1/5",["0","2/7"],["-5/12","7/12"]),"paired means and bounds")
q="qualified"
data={
    "A":(q,[1,1],[1,0],[],[],[0,0]),
    "B":(q,[1,0],[1,0],[],[],[1,1]),
    "C":(q,[0,1],[1,0],[],[],[-1,-1]),
    "D":("blocked",[1,0],[1,0],["control_clock_not_comparable"],[],None),
    "E":("blocked",[1,0],[0,None],["positive_sentinel_unexpected"],["negative_sentinel_missing"],None),
    "F":(q,[1,0],[1,0],[],[],[1,1]),
    "G":("blocked",[1,0],[1,1],["negative_sentinel_unexpected"],[],None),
    "H":(q,[1,None],[1,0],[],[],[0,1]),
    "I":(q,[None,1],[1,0],[],[],[-1,0]),
    "J":("pending",[1,0],[1,0],[],["pair_membership_unproved"],None),
    "K":(q,[0,0],[1,0],[],[],[0,0]),
    "L":("pending",[1,0],[None,0],[],["positive_sentinel_missing"],None),
}
need(set(m["cards"])==set(data),"identities")
cols=("status","raw_arms","sentinels","reasons","gaps","qualified_difference_bounds")
for k,v in data.items():
    card=m["cards"][k]
    need(tuple(card[x] for x in cols)==v,k)
    need(card["planned_difference_bounds"]==(v[-1] if v[-1] is not None else [-1,1]),k+" planned")
need(r["negative_manifest_controls"]=={
    "duplicated":{"status":"invalid_manifest","reason":"planned_roster_or_duplicate"},
    "dropped":{"status":"invalid_manifest","reason":"planned_roster_or_duplicate"},
    "nonbinary":{"status":"invalid_manifest","reason":"invalid_binary_outcome"}},"invalid inputs")
print("pencil audit: 12 planned, 7 qualified, 5 exact; 3 invalid manifests rejected")
