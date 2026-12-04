"""Synthetic offline measurements only; never connects to hardware."""
import json
from fractions import Fraction as F

# (tag, left displacement, right displacement, jaw aperture change)
# Model units and arbitrary aperture units, not commands or real calibration.
GOOD = (
    ("c+",1,1,6), ("c-",-1,-1,-6),
    ("d+",1,-1,1), ("d-",-1,1,-1),
    ("l+",1,0,F(7,2)), ("l-",-1,0,F(-7,2)),
    ("r+",0,1,F(5,2)), ("r-",0,-1,F(-5,2)),
)
EXPECTED = {k:(l,r) for k,l,r,_ in GOOD}

def report(rows, error=F(1,4)):
    entries={}
    if error<0:
        raise ValueError("negative error bound")
    for tag,left,right,y in rows:
        if tag in entries or EXPECTED.get(tag)!=(left,right):
            return {"state":"invalid_design"}
        entries[tag]=F(y)
    if set(entries)!=set(EXPECTED):
        return {"state":"incomplete_design"}
    def slope(pair):
        return (entries[pair+"+"]-entries[pair+"-"])/2
    g={x:slope(x) for x in "cdlr"}
    if abs(g["c"]-(g["l"]+g["r"]))>3*error or abs(g["d"]-(g["l"]-g["r"]))>3*error:
        return {"state":"not_locally_additive"}
    def interval(a):
        return max(F(0),abs(a)-error),abs(a)+error
    c,d=interval(g["c"]),interval(g["d"])
    axis="common" if c[0]>d[1] else "differential" if d[0]>c[1] else None
    if axis is None:
        return {"state":"unresolved"}
    sign="opens_for_positive" if g[axis[0]]>0 else "closes_for_positive"
    return {"state":"identified_in_fixture","dominant":axis,"positive":sign,
            "slopes":{x:str(g[x]) for x in g}}

if __name__=="__main__":
    print(json.dumps(report(GOOD),sort_keys=True,indent=2))
