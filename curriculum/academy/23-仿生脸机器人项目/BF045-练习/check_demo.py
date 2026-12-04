import itertools
import json
from pathlib import Path
import sys

P=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
data=json.loads(P.read_text(encoding="utf-8"))
wanted={
    "clean":("later",[12,20],None), "queue":("later",[12,20],None),
    "reverse":("earlier",[-6,-2],None), "ambiguous":("includes-zero",[-2,5],None),
    "zero-edge":("includes-zero",[0,6],None), "other-event":("unknown",None,"identity"),
    "restart":("unknown",None,"epoch"), "missing-map":("unknown",None,"missing"),
    "missing-image":("unknown",None,"missing"), "wrong-stage":("unknown",None,"stage"),
    "bad-bracket":("unknown",None,"interval"), "timestamp-only":("unknown",None,"stage"),
    "shifted-origin":("later",[12,20],None),
}
if set(data["raw"])!=set(wanted) or set(data["result"])!=set(wanted):
    raise SystemExit("missing or extra case")
for k,(state,bounds,reason) in wanted.items():
    if data["result"][k]!=dict(state=state,interval=bounds,reason=reason):
        raise SystemExit("result mismatch: "+k)
    if bounds is not None:
        r=data["raw"][k]
        product=[c+m-f for f,c,m in itertools.product(*(range(r[i][0],r[i][1]+1) for i in ("fb","cam","tx")))]
        if [min(product),max(product)]!=bounds:
            raise SystemExit("enumeration mismatch: "+k)
a=data["raw"]["clean"]
q=data["raw"]["queue"]
if {k for k in a if a[k]!=q[k]}!={"arrival"}:
    raise SystemExit("queue case is not a one-variable control")
print("PASS BF045: 13 synthetic cases, signed extrema and evidence gates")
