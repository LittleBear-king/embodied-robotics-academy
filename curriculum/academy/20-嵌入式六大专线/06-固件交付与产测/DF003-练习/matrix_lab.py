"""Offline exact-product compatibility checks, using invented board revisions."""
from dataclasses import dataclass
import re
def revision(s):
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", s):
        raise ValueError(s)
    return tuple(map(int, s.split(".")))
@dataclass(frozen=True)
class Rule:
    part:str
    variant:str
    low:str
    high:str
    tested:tuple
def classify(rules, part, variant, rev):
    try:
        value=revision(rev)
        for r in rules:
            lo,hi=revision(r.low),revision(r.high)
            if lo>hi or any(not lo<=revision(t)<=hi for t in r.tested):
                return "INVALID_MATRIX"
    except ValueError:
        return "INVALID_INPUT"
    fit=[r for r in rules if (r.part,r.variant)==(part,variant)
         and revision(r.low)<=value<=revision(r.high)]
    if len(fit)>1: return "AMBIGUOUS"
    if not fit: return "NO_RULE"
    return "ELIGIBLE" if rev in fit[0].tested else "UNTESTED"
if __name__=="__main__":
    r=Rule("CTRL","ABS","1.8","1.12",("1.8","1.10","1.12"))
    matrix=[r]
    def check(p,v,x,w,m=None):
        got=classify(matrix if m is None else m,p,v,x)
        assert got==w,(x,w,got)
        print(p,v,x,got)
    for x in ("1.8","1.10","1.12"): check("CTRL","ABS",x,"ELIGIBLE")
    for x in ("1.7","1.13","2.0"): check("CTRL","ABS",x,"NO_RULE")
    check("CTRL","ABS","1.9","UNTESTED")
    check("CTRL","INC","1.10","NO_RULE")
    check("PWR","ABS","1.10","NO_RULE")
    check("CTRL","ABS","1.010","INVALID_INPUT")
    check("CTRL","ABS","1.10","AMBIGUOUS",[r,r])
    check("CTRL","ABS","1.10","INVALID_MATRIX",[Rule("CTRL","ABS","2.0","1.0",())])
