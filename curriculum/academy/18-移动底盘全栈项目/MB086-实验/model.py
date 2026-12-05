from collections import deque
from pathlib import Path
import json


def evaluate(case):
    cap,limit,tail=(case[k] for k in ("capacity","age","tail"))
    if any(type(x) is not int for x in (cap,limit,tail)) or cap<1 or min(limit,tail)<0:
        raise ValueError("invalid classroom contract")
    queue=deque()
    seen=set()
    logs=[]
    counts=dict(arrivals=0,capacity=0,expired=0,used=0,empty=0)
    last=None
    peak=0
    previous=None
    for row in case["events"]:
        kind,t,*payload=row
        if type(t) is not int or (previous is not None and t<previous):
            raise ValueError("invalid classroom event order")
        previous=t
        detail={"t":t,"event":kind}
        if kind=="in":
            identity,source,value=payload
            if identity in seen or not isinstance(identity,str) or not identity or type(source) is not int or source>t:
                raise ValueError("invalid classroom sample")
            seen.add(identity)
            counts["arrivals"]+=1
            removed=None
            if len(queue)==cap:
                removed=queue.popleft()[0]
                counts["capacity"]+=1
            queue.append((identity,source,t,value))
            detail.update(id=identity,evicted=removed)
        elif kind=="take":
            if payload:
                raise ValueError("invalid classroom take")
            if not queue:
                counts["empty"]+=1
                detail.update(kind="empty",id=None)
            else:
                identity,source,arrival,value=queue.popleft()
                age=t-source
                key="used" if age<=limit else "expired"
                counts[key]+=1
                detail.update(kind=key,id=identity,age=age,wait=t-arrival)
                if key=="used":
                    last=dict(id=identity,source=source,t=t,value=value)
        else:
            raise ValueError("unknown classroom event")
        peak=max(peak,len(queue))
        detail["depth"]=len(queue)
        logs.append(detail)
    visible=logs[-tail:] if tail else []
    return dict(counts=counts,last=last,pending=[x[0] for x in queue],peak=peak,
                visible=visible,truncated=len(logs)-len(visible))


if __name__=="__main__":
    cards=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({c["id"]:evaluate(c) for c in cards},sort_keys=True))
