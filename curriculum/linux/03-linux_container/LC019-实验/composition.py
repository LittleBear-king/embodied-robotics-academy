import json
from pathlib import Path

LAYERS=("process","user","mount","ipc","network","clock")

def audit(plan, rows):
    expected=set(plan["requirements"])
    if expected != set(LAYERS):
        raise ValueError("unknown lesson contract")
    notes=[]
    complete=True
    for layer in LAYERS:
        scope, outcome=plan["requirements"][layer]
        candidates=[r for r in rows if r[:3]==plan["identity"] and r[3]==layer]
        local=[r for r in candidates if r[4]==scope]
        if len(local)>1:
            state="ambiguous"
        elif not local:
            state="wrong-scope" if candidates else "missing"
        else:
            state="confirmed" if local[0][5]==outcome else "contradicted"
        complete &= state=="confirmed"
        notes.append((layer,state))
    return "model-contract-met" if complete else "model-contract-not-met",tuple(notes)

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    data=fixtures()
    for name,rows in data["cases"].items():
        overall,notes=audit(data["plan"],rows)
        print(name,overall,*(f"{layer}:{status}" for layer,status in notes))
