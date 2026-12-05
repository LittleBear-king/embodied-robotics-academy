import json
from pathlib import Path

FRAMES = {"command":"request","wheel":"axis","model":"estimate","ground":"floor"}


def audit(cards):
    if type(cards) is not list:
        raise ValueError("series schema")
    states = {kind:set() for kind in FRAMES}
    ignored = []
    for index, row in enumerate(cards):
        if type(row) is not list or len(row)!=6:
            raise ValueError("row schema")
        kind,subject,window,frame,lo,hi=row
        if (type(kind) is not str or kind not in FRAMES or subject not in ("T","U")
                or window not in ("W","V") or frame not in FRAMES.values()
                or type(lo) is not int or type(hi) is not int or not -20<=lo<=hi<=20):
            raise ValueError("field schema")
        reasons = []
        if subject!="T":
            reasons.append("other-subject")
        if window!="W":
            reasons.append("other-window")
        if frame!=FRAMES[kind]:
            reasons.append("wrong-frame")
        if reasons:
            ignored.append([index,reasons])
        else:
            states[kind].add("positive" if lo>0 else "negative" if hi<0 else "zero-possible")
    stages = {kind:("missing" if not value else next(iter(value)) if len(value)==1 else "mixed")
              for kind,value in states.items()}
    return {"states":stages,"included_bands":{k:sorted(v) for k,v in states.items()},"ignored":ignored,
            "paper_ground_nonzero":stages["ground"] in ("positive","negative"),
            "actual_motion":"not-tested","permits_real_action":False}


if __name__=="__main__":
    rows=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([audit(r) for r in rows],sort_keys=True,indent=2))
