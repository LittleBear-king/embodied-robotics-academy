from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path

FIELDS=("cpu","mem_events","io","pressure","tasks")
IDENT=("scope","epoch","clock")

def check(bundle):
    rules=bundle["rules"]
    points=bundle["points"]
    if len(points)!=4 or [p["stage"] for p in points] != ["start","ready","busy","tail"]:
        return {"state":"LAYOUT"}
    if rules["scope"] != points[0]["scope"] or any(
        not points[0].get(k) or p.get(k)!=points[0][k] for p in points for k in IDENT
    ):
        return {"state":"IDENTITY"}
    t=[p.get("t") for p in points]
    if any(type(x) is not int for x in t) or any(a>=b for a,b in zip(t,t[1:])):
        return {"state":"CLOCK"}
    if rules["valid"] != [t[0],t[-1]]:
        return {"state":"POLICY_WINDOW"}
    head=[]
    for cap,use in rules["task_chain"]:
        if cap is None or (cap!="max" and use is None):
            return {"state":"POLICY_MISSING"}
        if cap!="max":
            if type(cap) is not int or type(use) is not int or min(cap,use)<0:
                return {"state":"POLICY_VALUE"}
            head.append(cap-use)
    if not head:
        return {"state":"POLICY_MISSING"}
    if rules["task_chain"][-1][1] != points[0].get("tasks"):
        return {"state":"TASK_BASELINE"}
    io=[]
    for rate in rules["io_chain"]:
        if rate is None:
            return {"state":"POLICY_MISSING"}
        if rate!="max":
            if type(rate) is not int or rate<=0:
                return {"state":"POLICY_VALUE"}
            io.append(rate)
    if not io:
        return {"state":"POLICY_MISSING"}
    changes=[]
    for a,b in zip(points,points[1:]):
        if any(type(p.get(k)) is not int or p[k]<0 for p in (a,b) for k in FIELDS):
            return {"state":"FIELD"}
        d=[b[k]-a[k] for k in FIELDS]
        dt=b["t"]-a["t"]
        if min(d[:4])<0 or d[3]>dt:
            return {"state":"COUNTER"}
        changes.append(d+[dt])
    total=[sum(x) for x in zip(*changes)]
    source=changes[1]
    rate=Fraction(source[2]*1000000,source[-1])
    w,h=rules["paper_pressure"]
    if type(w) is not int or type(h) is not int or not 0<h<=w<=source[-1]:
        return {"state":"WINDOW"}
    d=source[3]
    lo,hi=max(0,d-(source[-1]-w)),min(w,d)
    pressure="GUARANTEED" if lo>=h else "EXCLUDED" if hi<h else "UNRESOLVED"
    return dict(state="QUALIFIED_SYNTHETIC", task_head=min(head), io_ceiling=min(io),
                deltas=changes, total=total, busy_io_rate=str(rate),
                busy_io_above_reference=rate>min(io), pressure=[pressure,lo,hi])

def cases():
    data=json.loads(Path(__file__).with_name("fixture.json").read_text(encoding="utf8"))
    yield "baseline",data["base"],data["expected"]
    for name,path,value,want in data["alternatives"]:
        b=deepcopy(data["base"])
        target=b
        for key in path[:-1]:
            target=target[key]
        target[path[-1]]=value
        yield name,b,{"state":want}

if __name__=="__main__":
    results=[(name,check(b),want) for name,b,want in cases()]
    for name,got,want in results:
        print(name,json.dumps(got,sort_keys=True),"PASS" if got==want else "FAIL")
    raise SystemExit(any(g!=w for _,g,w in results))
