import json
from collections import deque
from pathlib import Path

def replay(initial, arrivals, total, rotate):
    n=len(initial)
    if (not n or type(total) is not int or total < 1 or total != len(arrivals) or type(rotate) is not bool
        or any(len(r)!=n for r in arrivals) or
        any(type(x) is not int or x<0 for r in [initial,*arrivals] for x in r)):
        raise ValueError("invalid ledger")
    queues=[deque([0]*count) for count in initial]
    token=0
    trace=[]
    waits=[[] for _ in initial]
    for tick, row in enumerate(arrivals):
        for q, amount in zip(queues,row):
            q.extend([tick]*amount)
        chosen=next((i for j in range(n) if queues[i:=(token+j)%n]),None)
        trace.append(chosen)
        if chosen is not None:
            waits[chosen].append(tick-queues[chosen].popleft())
            if rotate:
                token=(chosen+1)%n
    pending=[[total-born for born in q] for q in queues]
    return {"trace":trace,"waits":waits,"pending_age":pending}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    for rotate in (False,True):
        print("rotating" if rotate else "fixed",json.dumps(replay(**fixture(),rotate=rotate)))
