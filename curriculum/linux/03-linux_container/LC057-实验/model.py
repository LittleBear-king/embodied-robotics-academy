import json
from pathlib import Path

ITEMS = ("a","b","c")


def replay(case):
    states={i:"waiting" for i in ITEMS}
    attempts=dict.fromkeys(ITEMS,0)
    cancelled=False
    trace=[]
    for event in case["events"]:
        tag,*args=event
        if tag=="dispatch" and not args:
            todo=next((i for i in ITEMS if states[i] in ("waiting","retry")),None)
            if cancelled:
                action="stop-dispatch"
            elif todo is None:
                action="no-work"
            else:
                attempts[todo]+=1
                states[todo]="inflight"
                action=[todo,attempts[todo]]
        elif tag=="cancel" and not args:
            action="already-cancelled" if cancelled else "cancelled"
            cancelled=True
            for i in ITEMS:
                if states[i] in ("waiting","retry"):
                    states[i]="skipped" if attempts[i]==0 else "cancelled-retry"
        elif tag=="result":
            i,n,verdict=args
            if i not in ITEMS or type(n) is not int or verdict not in ("ok","retryable","terminal"):
                raise ValueError("result shape")
            if states[i]!="inflight" or n!=attempts[i]:
                action="not-current"
            elif verdict=="ok":
                states[i],action="matched","confirmed"
            elif verdict=="terminal":
                states[i],action="failed","confirmed"
            elif cancelled:
                states[i],action="cancelled-retry","confirmed"
            else:
                states[i],action=("retry" if n<2 else "failed"),"confirmed"
        else:
            raise ValueError("event")
        trace.append([tag,action,list(states.values())])
    diff={i:"equal" if states[i]=="matched" else
          "unknown" if states[i]=="inflight" else "different" for i in ITEMS}
    return dict(cancelled=cancelled,actual=dict(states),attempts=attempts,difference=diff,trace=trace)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(replay(f)))
