"""Exact-rational affine fit for paired paper-clock observations."""
from fractions import Fraction as F
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def points(rows):
    seen=set()
    out=[]
    for name,x,y in rows:
        if type(name) is not str or not name.strip() or name in seen: raise ValueError("bad anchor identity")
        if type(x) is not int or type(y) is not int: raise ValueError("need integer marks")
        seen.add(name);out.append((name,x,y))
    return out
def fit(rows):
    rows=points(rows)
    if len(rows)<2: raise ValueError("need at least two anchors")
    mx=F(sum(x for _,x,_ in rows),len(rows))
    my=F(sum(y for _,_,y in rows),len(rows))
    xx=sum((x-mx)**2 for _,x,_ in rows)
    if not xx: raise ValueError("anchor times not spread")
    slope=sum((x-mx)*(y-my) for _,x,y in rows)/xx
    if slope<=0: raise ValueError("clock map not positively oriented")
    return slope,my-slope*mx,(min(x for _,x,_ in rows),max(x for _,x,_ in rows))
def evaluate(model,rows):
    a,b,(lo,hi)=model
    return [dict(event=n,residual_ms=str(y-(a*x+b)),inside_fit_range=lo<=x<=hi)
            for n,x,y in points(rows)]
def report(f):
    m=fit(f["fit"])
    return dict(slope=str(m[0]),offset_ms=str(m[1]),fit_range_ms=list(m[2]),
                fit_rows=evaluate(m,f["fit"]),check_rows=evaluate(m,f["check"]))
def load(): return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__": print(json.dumps(report(load()),indent=2))
