"""Offline branch comparison using synthetic matched readings."""
import json
from fractions import Fraction as F

POSITIONS=(0,1,2)
DATA={
  "bare_up":(0,9,19), "bare_down":(1,10,19),
  "skin_up":(-2,6,16), "skin_down":(2,10,19),
}

def factorial(replay,matched):
    if not matched:
        return {"state":"conditions_not_matched"}
    if set(replay)!=set(DATA) or any(len(q)!=len(POSITIONS) for q in replay.values()):
        return {"state":"unpaired"}
    if any(x is None for q in replay.values() for x in q):
        return {"state":"missing"}
    a=[F(y)-F(x) for x,y in zip(replay["bare_up"],replay["bare_down"])]
    b=[F(y)-F(x) for x,y in zip(replay["skin_up"],replay["skin_down"])]
    return {"state":"paper_contrast","bare_gap":a,"skin_gap":b,
            "extra_gap":[y-x for x,y in zip(a,b)]}

if __name__=="__main__":
    print(json.dumps(factorial(DATA,True),sort_keys=True,indent=2,default=str))
