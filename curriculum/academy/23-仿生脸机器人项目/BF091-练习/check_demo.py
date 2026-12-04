"""Hand oracle and independent coverage combinatorics."""
import itertools
import json
import sys
from pathlib import Path

NAMES=["reference","axis_mismatch","loose_connection","corner_detachment","neck_obstruction"]
EXPECTED=[
    ("REFERENCE_MATCH",[NAMES[0]],4),
    *(("SIGNATURE_MATCH",[k],4) for k in NAMES[1:]),
    ("AMBIGUOUS",NAMES[:2],3),
    ("AMBIGUOUS",NAMES[:2],3),
    ("AMBIGUOUS",[NAMES[0],NAMES[2]],3),
    ("AMBIGUOUS",NAMES,0),
    ("OUTSIDE_LIBRARY",[],4),
    ("PARTIAL_UNIQUE",[NAMES[1]],3),
    ("OUTSIDE_LIBRARY",[],4),
    ("AMBIGUOUS",[NAMES[0],NAMES[4]],3),
]


def verify(doc):
    if doc["kind"]!="BF091-paper-v1" or doc["channels"]!=["route","link","skin","neck"]:
        raise ValueError("identity")
    cases=doc["cases"]
    if [c["case"] for c in cases]!=NAMES+["missing_route","echo_route","old_link","all_missing",
                                          "combined","unique_partial","wrong_value","false_static_neck"]:
        raise ValueError("case order")
    if [(c["result"],c["matches"],c["observed"]) for c in cases]!=EXPECTED:
        raise ValueError("manual truth")
    for c in cases:
        eligible={i:c["raw"][i] for i in range(4) if c["roles"][i]=="observation" and c["epochs"][i]==7}
        if c["effective"]!=[eligible.get(i) for i in range(4)]:
            raise ValueError("admission ledger")
    # With k<4 witnessed columns, exactly k faults project uniquely,
    # and the reference plus the remaining 4-k faults collide.
    masks=list(itertools.product((False,True),repeat=4))
    if len(doc["masks"])!=len(masks):
        raise ValueError("grid length")
    for row,m in zip(doc["masks"],masks):
        k=sum(m)
        want={"REFERENCE_MATCH":1,"SIGNATURE_MATCH":4} if k==4 else {"AMBIGUOUS":5-k}
        if 0<k<4:
            want["PARTIAL_UNIQUE"]=k
        if row["mask"]!=list(m) or row["counts"]!=want:
            raise ValueError("independent mask formula")
    print("BF091 PASS: 13 synthetic cards, 80 mask/signature cases")


if __name__=="__main__":
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(p.read_text(encoding="utf-8")))
