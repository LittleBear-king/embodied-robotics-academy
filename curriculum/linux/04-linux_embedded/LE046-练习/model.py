"""A paper PWM capability model. This program never accesses devices."""
from fractions import Fraction as F
import json
from pathlib import Path
FIXTURE = Path(__file__).with_name("cases.json")

def assess(card):
    period,width = F(card["period"]),F(card["width"])
    if not 0 <= width <= period or period <= 0:
        return ("reject",)
    inactive = "high" if card["reverse"] else "low"
    if not card["enabled"]:
        level = card["stopped"]
        return ("disabled",level,level==inactive if level in ("low","high") else None)
    shape = "zero" if width==0 else "full" if period==width else "middle"
    if shape in ("zero","full"):
        cap = card[shape]
        if cap is None:
            return ("unknown",)
        if not cap:
            return ("reject",)
    candidates = []
    for p in range(2,7):
        for w in range(p+1):
            label = "zero" if not w else "full" if p==w else "middle"
            if shape==label:
                candidates.append((abs(3*p-period),abs(3*w-width),p,w))
    _,_,p,w = min(candidates)
    active = F(w,p)
    high = 1-active if card["reverse"] else active
    return ("nominal",3*p,3*w,active,high,active-width/period)

def report():
    f = json.loads(FIXTURE.read_text())
    return {name:assess(f["base"] | patch) for name,patch in f["variants"].items()}

if __name__=="__main__":
    print(json.dumps(report(),default=str,sort_keys=True))
