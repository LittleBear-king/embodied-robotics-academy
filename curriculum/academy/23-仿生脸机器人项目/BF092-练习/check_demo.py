"""Independent fixed expectations and row-level arithmetic."""
import json
import sys
from pathlib import Path

EXPECTED=[
 ("a1","DEMO_EVENT",120,[80,120],[0,1,2,3],[0,1,1,2]),
 ("a2","NO_EVENT_THROUGH",120,None,[0,1,2,3],[0,1,1,1]),
 ("b1","NO_EVENT_THROUGH",120,None,[0,0,1,2],[0,1,1,2]),
 ("b2","NO_EVENT_THROUGH",80,None,[0,0,1],[0,0,1]),
 ("wrong_batch","BATCH_MISMATCH",None,None,None,None),
 ("short_rest","OBSERVATION_INVALID",0,None,None,None),
 ("other_action","OBSERVATION_INVALID",0,None,None,None),
 ("reference_shift","OBSERVATION_INVALID",0,None,None,None),
 ("empty","OBSERVATION_INVALID",0,None,None,None),
 ("missing_count","COUNT_INVALID",None,None,None,None),
 ("duplicate_count","COUNT_INVALID",None,None,None,None),
]
GROUPS={"paper-A":{"units":["a1","a2"],"common":120,"paired_loss":[3,3],"observed_events":1},
        "paper-B":{"units":["b1","b2"],"common":80,"paired_loss":[1,1],"observed_events":0}}


def verify(r, folder):
    if r["contract"]!="BF092-synthetic-v1" or r["groups"]!=GROUPS or len(r["records"])!=11:
        raise ValueError("paper scope or groups")
    for x,w in zip(r["records"],EXPECTED):
        vals=x["values"] or {"loss":None,"growth":None}
        if (x["case"],x["status"],x["exposure"],x["event_interval"],vals["loss"],vals["growth"])!=w:
            raise ValueError("hand truth: "+x["case"])
        if x["values"] is not None:
            raw=x["rows"]
            if any(v["peak"]+loss!=raw[0]["peak"] or v["residual"]-growth!=raw[0]["residual"]
                   for v,loss,growth in zip(raw,vals["loss"],vals["growth"])):
                raise ValueError("row differences")
    if folder:
        for batch in GROUPS:
            x=json.loads((folder/(batch+".json")).read_text())
            if x!=[v for v in r["records"] if v["batch"]==batch]:
                raise ValueError("batch archive")
    print("BF092 PASS: 11 ledgers, four units, two batch archives")


if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(path.read_text()),Path(sys.argv[2]) if len(sys.argv)>2 else None)
