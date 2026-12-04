"""Paper-only two-view disparity counterexample."""
from fractions import Fraction as F
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def load(): return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
def shifted(q):
    if q["offset_ms"] is None:return None
    x,y=q["exposure_ms"];b=q["offset_ms"]
    if any(type(t) is not int for t in (x,y,b)) or x>y:raise ValueError("invalid exposure")
    return x+b,y+b
def report(d):
    a,b=[d["streams"][key] for key in ("A","B")]
    if not a["frame"] or a["frame"]!=b["frame"]:raise ValueError("different source object")
    f,B=F(d["focal"]),F(d["baseline"])
    if f<=0 or B<=0:raise ValueError("positive camera parameters required")
    limit=d["max_exposure_gap_ms"]
    if type(limit) is not int or limit<0:raise ValueError("bad tolerance")
    p,q=shifted(a),shifted(b)
    interval=None
    if p is None or q is None: decision="unknown_clock"
    else:
        lo,hi=q[0]-p[1],q[1]-p[0]
        interval=[lo,hi]
        if lo>=-limit and hi<=limit: decision="within"
        elif hi<-limit or lo>limit:decision="outside"
        else:decision="uncertain"
    disparity=a["u"]-b["u"]
    return dict(same_host_stamp=a["host_ms"]==b["host_ms"],exposure_gap_ms=interval,
                timing_status=decision,raw_disparity=disparity,naive_depth=None if disparity<=0 else str(f*B/disparity),
                certified_by_this_gate=decision=="within" and disparity>0)
if __name__=="__main__":print(json.dumps(report(load()),indent=2))
