from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import numpy as np

LABELS=("eligible","quality_excluded","scope_excluded")
PAPER={"S":(3,1,0),"R":(2,1,1)}

def need(ok,reason):
    if not ok: raise ValueError(reason)

def group(master,key):
    contract=master["cards"][key]
    rows=[r for r in master["rows"] if r["domain"]==key]
    need(all(r["origin"]==contract["origin"] for r in rows),"ORIGIN_MISMATCH")
    return contract,rows

def classify(master,row):
    if row["quality"]!="ok":
        return "quality_excluded"
    if row["domain"]=="R":
        evidence=master["grants"].get(row.get("grant"))
        if evidence is None:
            raise ValueError("MISSING_GRANT:"+row["id"])
        if evidence["record"]!=row["id"] or evidence["view"]!="mock_local":
            raise ValueError("BAD_GRANT:"+row["id"])
        if master["purpose"] not in evidence["purpose"]:
            return "scope_excluded"
    return "eligible"

def audit(master,key):
    card,rows=group(master,key)
    names=[classify(master,r) for r in rows]
    py=Counter(names)
    actual=tuple(py[k] for k in LABELS)
    idx={n:i for i,n in enumerate(LABELS)}
    counts=np.bincount([idx[k] for k in names],minlength=len(LABELS))
    np.testing.assert_array_equal(counts,list(PAPER[key]))
    need(actual==tuple(card[k] for k in LABELS)==PAPER[key] and sum(actual)==card["records"],"CARD")
    return actual

def derive(master,keys):
    # Return a dry-run plan only; a failed domain emits no partial plan.
    packed={}
    for key in keys:
        _,rows=group(master,key)
        packed[key]=[r["id"] for r in rows if classify(master,r)=="eligible"]
    return packed

def reject(task,why):
    try:
        task()
    except ValueError as e:
        need(str(e)==why,"WRONG_REJECTION")
    else:
        raise ValueError("BAD_ACCEPT")

def main():
    m=json.loads(Path(__file__).with_name("fixture.json").read_text(encoding="ascii"))
    for key in ("S","R"):
        print(key, audit(m,key))
    need(derive(m,("S","R"))=={"S":["S1","S2","S3"],"R":["R1","R2"]},"PLAN")
    bad=deepcopy(m)
    del bad["rows"][4]["grant"]
    reject(lambda:derive(bad,("S","R")),"MISSING_GRANT:R1")
    need(derive(bad,("S",))=={"S":["S1","S2","S3"]} and audit(bad,"S")==PAPER["S"],"ISOLATION")
    mislabeled=deepcopy(m)
    mislabeled["rows"][0]["domain"]="R"
    reject(lambda:derive(mislabeled,("R",)),"ORIGIN_MISMATCH")
    print("no_R1_pointer=joint_plan_blocked; standalone_S_recomputed")
    print("all input, pointers and plans are fictional, no actual training or recording")

if __name__=="__main__":
    main()
