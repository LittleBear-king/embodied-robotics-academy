import json
from pathlib import Path

KEYS=("identity","config","state","sample")
SCOPES=("attempt","role","clock")

def decide(c, query, rs):
    if type(query) is not int or query<c["wake"] or query>=c["end"]:
        return dict(status="outside-window",ignored=len(rs),proof={})
    by={k:set() for k in KEYS}
    ignored=0
    for r in rs:
        name=r.get("name")
        t=r.get("seen")
        if (any(r.get(k)!=c[k] for k in SCOPES) or type(t) is not int
            or not c["wake"]<=t<=query or name not in KEYS or type(r.get("value")) is not bool):
            ignored+=1
            continue
        if name=="sample":
            made=r.get("made")
            if type(made) is not int or not c["wake"]<=made<=t or query-made>c["ttl"]:
                ignored+=1
                continue
        by[name].add(r["value"])
    proof={k:("conflict" if len(v)==2 else ("yes" if True in v else
             ("no" if False in v else "unknown"))) for k,v in by.items()}
    if "conflict" in proof.values():
        status="conflicting"
    elif proof["identity"]=="no" or proof["config"]=="no" or proof["state"]=="no":
        status="needs-rebuild"
    elif proof["sample"]=="no":
        status="read-rejected"
    elif all(v=="yes" for v in proof.values()):
        status="read-qualified"
    else:
        status="pending"
    return dict(status=status,ignored=ignored,proof=proof)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def cards(c, states):
    return [dict(**{k:c[k] for k in SCOPES},name=k,value=v,seen=14,made=13)
            for k,v in states.items() if v is not None]

if __name__=="__main__":
    f=fixture()
    c=f["context"]
    print(json.dumps({k:decide(c,15,cards(c,v)) for k,v in f["examples"].items()},sort_keys=True))
