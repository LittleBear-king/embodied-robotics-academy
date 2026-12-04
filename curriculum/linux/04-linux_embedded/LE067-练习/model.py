import json
from pathlib import Path

def decide(c, x):
    at=x["at"]
    if type(at) is not int or not c["start"] <= at:
        return "reject-clock"
    if x["process"] is False:
        return "reject-process"
    if x["bound"] is False:
        return "reject-binding"
    if at>c["deadline"]:
        return "expired-attempt"
    if x["process"] is not True or x["bound"] is not True:
        return "pending-gates"
    r=x["receipt"]
    if r is None:
        return "pending-receipt"
    for k in ("epoch","config","device","clock","request"):
        if r.get(k)!=c[k]:
            return "reject-receipt-" + k
    times=(r["sent"],r["measured"],r["seen"])
    if not all(type(t) is int for t in times) or not c["start"]<=times[0]<=times[1]<=times[2]<=at:
        return "reject-causality"
    if at-times[1]>c["ttl"]:
        return "stale-receipt"
    if r["valid"] is not True:
        return "reject-quality" if r["valid"] is False else "pending-quality"
    return "ready-at-query"

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({name:decide(f["context"],scene) for name,scene in f["scenes"].items()},sort_keys=True))
