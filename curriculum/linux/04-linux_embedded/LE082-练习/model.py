import json
from pathlib import Path

GATES=("transfer","authorized","bytes","compatible","committed","readback")
SCOPE=("package","manifest","target","delivery")
LABELS=("no-transfer-evidence","download-complete","authorized-plan","byte-match",
        "eligible-for-installation","commit-evidence","paper-install-validated")

def evaluate(c,rs):
    data={k:set() for k in GATES}
    ignored=0
    for r in rs:
        name=r.get("name")
        if (any(r.get(k)!=c[k] for k in SCOPE) or name not in data
            or type(r.get("value")) is not bool
            or (name=="readback" and r.get("independent") is not True)):
            ignored+=1
            continue
        data[name].add(r["value"])
    states={k:("conflicting" if len(v)==2 else ("yes" if True in v else
              ("no" if False in v else "unknown"))) for k,v in data.items()}
    boundary=next((i for i,k in enumerate(GATES) if states[k]!="yes"),len(GATES))
    return dict(proven=LABELS[boundary],
                next_gate=None if boundary==len(GATES) else GATES[boundary],
                facts=states,ignored=ignored,boot="not-tested",business="not-tested")

def records(c,states):
    return [dict(c,name=k,value=v,independent=True) for k,v in states.items() if v is not None]

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({k:evaluate(f["context"],records(f["context"],v)) for k,v in f["examples"].items()},
                     sort_keys=True))
