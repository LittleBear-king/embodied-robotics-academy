from fractions import Fraction
import json
from pathlib import Path

NAMES=("front","rear","left","right","diameter")


def interval(x):
    if x is None:
        return None
    if (type(x) is not list or len(x)!=2 or any(type(e) is not int for e in x)
            or not -500<=x[0]<=x[1]<=500):
        raise ValueError("endpoint schema")
    return tuple(x)


def metric(lo,hi):
    status="positive" if lo>0 else "nonpositive" if hi<=0 else "overlaps-zero"
    return {"status":status,"range_mm":[str(lo),str(hi)]}


def explain(card):
    if type(card) is not dict or set(card)!={"frame",*NAMES} or card["frame"] not in (None,"body"):
        raise ValueError("layout schema")
    fields={k:interval(card[k]) for k in NAMES}
    def gap(first,second):
        a,b=fields[first],fields[second]
        if card["frame"] is None:
            return {"status":"frame-unknown","range_mm":None}
        if a is None or b is None:
            return {"status":"missing","range_mm":None}
        return metric(a[0]-b[1],a[1]-b[0])
    rad=fields["diameter"]
    return {"wheelbase_x":gap("front","rear"),"wheel_track_y":gap("left","right"),
            "nominal_radius":{"status":"missing","range_mm":None} if rad is None else
            metric(Fraction(rad[0],2),Fraction(rad[1],2)),
            "effective_radius":"not-established","physical_measurement":"not-run","permits_real_action":False}


if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([explain(r) for r in data],sort_keys=True,indent=2))
