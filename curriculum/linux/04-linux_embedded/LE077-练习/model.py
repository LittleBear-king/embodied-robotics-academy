import json
from pathlib import Path

CLAIMS={
 "idle":("idle-entry","idle-residency","idle-exit-window"),
 "dvfs":("active","request-selects-low","effective-fits-selection"),
 "thermal":("thermal-policy","cap-applied","work-cap-bound")
}
NAMES={p for xs in CLAIMS.values() for p in xs}

def evaluate(c,records):
    evidence={k:set() for k in NAMES}
    ignored=0
    for r in records:
        if (any(r.get(k)!=c[k] for k in ("domain","epoch","clock"))
            or type(r.get("seen")) is not int or not c["start"]<=r["seen"]<c["end"]
            or r.get("name") not in NAMES or type(r.get("value")) is not bool):
            ignored+=1
            continue
        evidence[r["name"]].add(r["value"])
    answer={}
    for mechanism, names in CLAIMS.items():
        cards=[evidence[x] for x in names]
        if any(len(s)==2 for s in cards):
            answer[mechanism]="conflicting"
        elif any(s=={False} for s in cards):
            answer[mechanism]="not-supported-in-window"
        elif all(s=={True} for s in cards):
            answer[mechanism]="supported-in-window"
        else:
            answer[mechanism]="unknown"
    return dict(status=answer,ignored=ignored)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def cards(c, states):
    return [dict(domain=c["domain"],epoch=c["epoch"],clock=c["clock"],seen=2+i%6,name=k,value=v)
            for i,(k,v) in enumerate(states.items()) if v is not None]

if __name__=="__main__":
    f=fixture()
    print(json.dumps({"display":f["observation"],"cases":{
        k:evaluate(f["context"],cards(f["context"],v)) for k,v in f["examples"].items()}},
        sort_keys=True))
