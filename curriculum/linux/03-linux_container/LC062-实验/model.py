import json
from pathlib import Path


def classify(snapshot, source, vlan):
    ports = {}
    for key, bridge, scopes, state, broadcast in snapshot:
        if key in ports:
            raise ValueError("duplicate port")
        if state not in ("forward","blocked","unknown") or broadcast not in ("allow","deny","unknown"):
            raise ValueError("flag")
        ports[key]=(bridge, scopes, state, broadcast)
    if source not in ports:
        return {"ingress":"unknown", "forward":[], "unknown":[], "why":{}}
    b, membership, state, _ = ports[source]
    if vlan not in membership or state=="blocked":
        return {"ingress":"denied", "forward":[], "unknown":[], "why":{}}
    if state=="unknown":
        return {"ingress":"unknown", "forward":[], "unknown":[], "why":{}}
    fwd, unknown, why=[], [], {}
    for k,(other, scopes,status, allow) in sorted(ports.items()):
        if k==source:
            result="ingress-port"
        elif b!=other:
            result="other-bridge"
        elif vlan not in scopes:
            result="other-vlan"
        elif status=="blocked" or allow=="deny":
            result="blocked"
        elif "unknown" in (status, allow):
            unknown.append(k)
            result="unknown"
        else:
            fwd.append(k)
            result="forward"
        why[k]=result
    return {"ingress":"accepted","forward":fwd,"unknown":unknown,"why":why}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    data=load()
    for c in data["cases"]:
        rows={r[0]:r[:] for r in data["base"]}
        for key,edits in c.get("change",{}).items():
            for col,value in edits:
                rows[key][col]=value
        yield c,list(rows.values())


if __name__=="__main__":
    for c,rows in examples():
        print(c["name"],json.dumps(classify(rows,c.get("source","A"),c.get("vlan",10))))
