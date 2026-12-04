import json
from pathlib import Path


def inspect(snapshot, query):
    rev, source, entry, kind, port = query
    found = [r for r in snapshot["mappings"] if r[:4] == [rev, entry, kind, port]]
    if len(found) != 1:
        return ["mapping-missing" if not found else "mapping-conflict", None]
    _,_,_,_,service,target_port = found[0]
    identity = [service, kind, target_port]
    policy = [r[-1] for r in snapshot["policy"] if r[:-1] == [rev, source, entry, kind, port,service,target_port]]
    if len(policy)>1:
        return ["policy-conflict",identity]
    if not policy or policy[0]=="unknown":
        return ["policy-unknown",identity]
    if policy[0]=="deny":
        return ["denied",identity]
    if policy[0]!="allow":
        raise ValueError("policy label")
    observed = [r[-1] for r in snapshot["service"] if r[:-1] == [rev,*identity]]
    if len(observed)>1:
        return ["service-conflict",identity]
    if not observed or observed[0]=="unknown":
        return ["service-unknown",identity]
    if observed[0] not in ("ready","closed"):
        raise ValueError("service label")
    return ["candidate" if observed[0]=="ready" else "service-closed",identity]


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for c in raw["cases"]:
        snap={k:[row[:] for row in rows] for k,rows in raw["base"].items()}
        for key,edits in c.get("edit",{}).items():
            for row,col,value in edits:
                snap[key][row][col]=value
        for key,rows in c.get("add",{}).items():
            snap[key].extend(rows)
        yield c,snap


if __name__=="__main__":
    for f,s in examples():
        print(f["name"],json.dumps(inspect(s,f["query"])))
