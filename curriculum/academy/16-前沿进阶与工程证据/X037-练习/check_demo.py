import json
import sys
from pathlib import Path

budget={
    "step4":{"A":[4,6,"3/5"],"B":[4,4,"1/2"]},
    "step5":{"A":[4,6,"3/5"],"B":[4,4,"1/2"]},
    "step6":{"A":[6,10,"4/5"],"B":[6,6,"7/10"]},
    "wall5":{"A":[2,3,"2/5"],"B":[4,4,"1/2"]},
    "wall6":{"A":[4,6,"3/5"],"B":[6,6,"7/10"]},
    "joint":{"A":[2,3,"2/5"],"B":[4,4,"1/2"]},
}
def hit(s,t,m):
    return dict(status="reached",point=[s,t,m])

target={
 "7/10":{"A":hit(6,10,"4/5"),"B":hit(6,6,"7/10"),"B_cut":hit(6,6,"7/10")},
 "4/5":{"A":hit(6,10,"4/5"),"B":dict(status="covered_no_seen_hit",point=None),
        "B_cut":dict(status="incomplete",point=None)},
}
actual=json.loads(Path(sys.argv[1]).read_bytes())
if actual!=dict(budget=budget,target_by_ten=target):
    raise SystemExit("hand-derived budget/quality witness mismatch")
print("six matched-budget rows, two targets, and distinct incomplete coverage verified")
