from ipaddress import IPv4Address, IPv4Network
import json
from pathlib import Path


def decide(tables, scope, dest):
    addr=IPv4Address(dest)
    if scope not in tables:
        return ("unknown-scope",None,None)
    rows=tables[scope]
    locals_=[(p,o) for p,k,o in rows if k=="local" and IPv4Network(p).prefixlen==32 and addr in IPv4Network(p)]
    if locals_:
        return ("local",locals_[0][0],None) if len(locals_)==1 else ("ambiguous",None,None)
    choices=[(IPv4Network(p),o) for p,k,o in rows if k=="edge" and addr in IPv4Network(p)]
    if not choices:
        return ("no-route",None,None)
    longest=max(net.prefixlen for net,_ in choices)
    winners=[(str(net),out) for net,out in choices if net.prefixlen==longest]
    return ("edge",*winners[0]) if len(winners)==1 else ("ambiguous",None,None)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for f in raw["cases"]:
        tables={k:v[:] for k,v in raw["tables"].items()}
        for scope,extra in f.get("add",{}).items():
            tables[scope].extend(extra)
        yield f,tables


if __name__=="__main__":
    for f,tables in examples():
        print(f["name"],json.dumps(decide(tables,f["scope"],f["dst"])))
