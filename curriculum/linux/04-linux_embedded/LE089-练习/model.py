import json
from pathlib import Path

SCOPE=("target","scope","policy","object")

def audit(f,at,rs,time_known):
    if type(f["threshold"]) is not int or f["threshold"]<1:
        raise ValueError("threshold")
    if time_known is not True or type(at) is not int:
        return dict(status="time-evidence-missing",matched=[],ignored=len(rs),permits_real_action=False)
    c=f["context"]
    accepted={}
    ignored=0
    for r in rs:
        k=r.get("signer")
        g=f["grants"].get(k)
        if (g is None or any(r.get(x)!=c[x] for x in SCOPE) or
            type(r.get("verified")) is not bool or not g["begin"]<=at<g["end"] or
            (g["revoked"] is not None and at>=g["revoked"])):
            ignored+=1
            continue
        accepted.setdefault(k,set()).add(r["verified"])
    matched=sorted(k for k,v in accepted.items() if v=={True})
    conflict=any(len(v)>1 for v in accepted.values())
    return dict(status=("conflicting" if conflict else
        ("threshold-evidenced-paper" if len(matched)>=f["threshold"] else "threshold-not-evidenced")),
        matched=matched,ignored=ignored,permits_real_action=False)

def specimen(f,signer,valid):
    return dict(f["context"],signer=signer,verified=valid)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    rs=[specimen(f,*x) for x in f["records"]]
    print(json.dumps({k:audit(f,t,rs,True) for k,t in f["audits"].items()}|{"unknown":audit(f,None,rs,False)},sort_keys=True))
