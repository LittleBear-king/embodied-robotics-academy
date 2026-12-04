import json
from pathlib import Path

CAP=8
BASE=2
MAX=4
STABLE=5


def replay(case):
    state="running"
    target="run"
    generation=1
    high=0
    streak=0
    since=0
    due=None
    previous=-1
    ledger=[]
    for t, kind, *args in case["rows"]:
        if type(t) is not int or t<0 or t<previous:
            raise ValueError("tick")
        previous=t
        if kind=="exit":
            if args!=[generation] or state!="running":
                action="ignore-exit"
            else:
                streak=0 if t-since>=STABLE else streak
                if target=="off":
                    state,action="stopped","disabled"
                elif streak>=MAX:
                    state,action="exhausted","exhausted"
                else:
                    delay=min(CAP,BASE << streak)
                    streak+=1
                    due=t+delay
                    state,action="waiting","schedule"
        elif kind=="tick":
            if state=="waiting" and t>=due:
                generation+=1
                high+=1
                state,action="requested","request"
                due=None
            else:
                action="hold"
        elif kind=="receipt":
            if args!=[generation] or state!="requested":
                action="ignore-receipt"
            else:
                since=t
                state,action="running","confirm"
        elif kind=="off":
            target="off"
            if state=="waiting":
                due=None
                state,action="stopped","cancel"
            else:
                action="disabled"
        else:
            raise ValueError("event")
        observed={"requested":"unknown","running":"running"}.get(state,"stopped")
        difference=("unknown" if observed=="unknown" else
                    "equal" if (observed=="running")== (target=="run") else "different")
        ledger.append([t,kind,target,observed,difference,action,generation,streak,due])
    return dict(ledger=ledger,requests=high,final=state)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(replay(f)))
