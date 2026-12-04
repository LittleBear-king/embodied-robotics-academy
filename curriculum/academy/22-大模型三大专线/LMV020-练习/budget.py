"""Paper-only pose error certificate under explicitly bounded assumptions."""
from fractions import Fraction as F
from pathlib import Path
import json
P=Path(__file__).resolve().parent
def quantity(v):
    if type(v) not in (int,str):raise ValueError("expected explicit integer or rational text")
    v=F(v)
    if v<0:raise ValueError("nonnegative bound required")
    return v
def audit(d):
    if d["axes"]!="right-handed" or not all(d.get(k) for k in ("source","target","version","parents")):
        raise ValueError("missing spatial provenance")
    lever=quantity(d["lever_mm"]); limit=quantity(d["limit_mm"])
    total=F(0); seen=set(); missing=[]; terms={}
    for a in d["entries"]:
        n=a["name"]
        if n in seen or not n or not a["evidence"]:raise ValueError("duplicate or undocumented term")
        seen.add(n)
        unit=a["unit"]
        if unit not in ("mm","mrad"):raise ValueError("unsupported unit")
        if a["value"] is None:
            missing.append(n);terms[n]=None;continue
        q=quantity(a["value"])
        actual=q if unit=="mm" else q*lever/1000
        terms[n]=str(actual);total+=actual
    return dict(version=d["version"],source=d["source"],target=d["target"],
                covered_upper_mm=str(total),total_upper_mm=None if missing else str(total),
                missing=sorted(missing),terms_mm=terms,limit_mm=str(limit),
                verdict="unconfirmed" if missing else "within_budget" if total<=limit else "not_certified")
def load():return json.loads((P/"fixture.json").read_text(encoding="utf8"))
if __name__=="__main__":print(json.dumps(audit(load()),indent=2))
