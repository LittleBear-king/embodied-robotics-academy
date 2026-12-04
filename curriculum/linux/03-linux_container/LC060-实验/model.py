import json
from pathlib import Path

LIMIT=2
SCOPE="paper-hall"


def replay(f):
    current=f.get("generation",8)
    used=f.get("used",0)
    pending=f.get("pending",False)
    cancelled=f.get("cancelled",False)
    if type(current) is not int or current<1 or type(used) is not int or not 0<=used<=LIMIT:
        raise ValueError("history")
    if type(pending) is not bool or type(cancelled) is not bool or pending and not used:
        raise ValueError("pending")
    trace=[]
    proposals=[]
    for number,row in enumerate(f["rounds"],1):
        gen, actual, dep, name, shift, cancel, receipt=row
        if actual not in ("blue","green",None) or dep not in ("ready","unknown","no") or name not in ("ours","free","other"):
            raise ValueError("row")
        cancelled=cancelled or cancel
        before=used
        diff="unknown" if gen!=current or shift or actual is None else "equal" if actual=="blue" else "different"
        if gen!=current or shift:
            action="resample"
        elif receipt=="confirm" and actual=="blue" and name=="ours" and pending:
            pending=False
            action="closed-confirmed"
        elif pending:
            if receipt=="not-applied" and actual=="green":
                pending=False
                action="released"  # a new round must requalify all gates
            else:
                action="hold-receipt"
        elif cancelled:
            action="cancelled"
        elif name=="other":
            action="name-conflict"
        elif diff=="equal" and name=="ours":
            action="already-equal"
        elif diff=="unknown":
            action="hold-observation"
        elif dep!="ready":
            action="hold-dependency"
        elif used==LIMIT:
            action="exhausted"
        else:
            used+=1
            pending=True
            action="propose"
            proposals.append([number,[SCOPE,"caption",current,"blue"],used])
        trace.append([number,diff,action,before,used,pending,cancelled])
        if action in {"closed-confirmed","cancelled","name-conflict","already-equal","exhausted"}:
            break
    return dict(trace=trace,proposals=proposals,external=0)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(replay(f)))
