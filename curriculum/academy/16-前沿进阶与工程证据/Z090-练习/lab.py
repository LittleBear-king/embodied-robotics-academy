import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

RANGES=((0,0),(3,4),(3,5),(5,6),(-1,0),(-2,-1))
ACTIONS=("open","submitted","confirmed","old_epoch")

def classify(lo,hi):
    if 0<=lo<=hi<=4:
        return "pass"
    if hi<0 or lo>4:
        return "fail"
    return "unknown"

def evaluate(bounds,scope,materials,version,approval,action):
    tech=None
    action_state={"open":"open","submitted":"needs_check","confirmed":"closed",
                  "old_epoch":"stale_evidence"}[action]
    if not scope:
        decision="outside_scope"
    elif not materials:
        decision="missing_materials"
    elif not version:
        decision="wrong_version"
    else:
        tech=classify(*bounds)
        if tech=="fail":
            decision="technical_fail"
        elif tech=="unknown":
            decision="technical_unknown"
        elif action_state!="closed":
            decision="await_action"
        elif not approval:
            decision="await_authority"
        else:
            decision="approve_offline"
    return dict(technical=tech,action=action_state,nonblocking="open",decision=decision)

def report():
    rows=[]
    for r,s,m,v,a,h in product(RANGES,(False,True),(False,True),(False,True),(False,True),ACTIONS):
        rows.append([list(r),s,m,v,a,h,evaluate(r,s,m,v,a,h)])
    anchors=dict(edge=[classify(0,0),classify(3,4),classify(-1,0),classify(5,6)],
                 base=evaluate((0,0),True,True,True,True,"confirmed"),
                 altered=[evaluate((0,0),*flags,status)["decision"] for flags,status in
                          [((True,True,True,False),"confirmed"),((True,True,True,True),"old_epoch"),
                           ((False,True,True,True),"confirmed")]])
    return dict(version="Z090.paper.1",rows=rows,anchors=anchors,
                counts=dict(Counter(row[6]["decision"] for row in rows)),
                technical=dict(Counter(row[6]["technical"] for row in rows if row[6]["technical"])))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
