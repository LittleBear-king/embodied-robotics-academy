import json
from pathlib import Path

def run(start,budget,events,renew=False):
    if type(start) is not int or start<0 or type(budget) is not int or budget<0 or type(renew) is not bool:
        raise ValueError("contract")
    last=start
    for at,kind,cost in events:
        if (type(at) is not int or at<last or kind not in ("interrupt","ready","cancel")
                or type(cost) is not int or cost<0 or (kind!="interrupt" and cost)):
            raise ValueError("event")
        last=at
    now=start
    deadline=start+budget
    trace=[]
    for at,kind,cost in events:
        if now>=deadline or at>=deadline:
            return ("expired",max(now,deadline),trace)
        effective=max(now,at)
        trace.append((at,kind,deadline-effective))
        if kind!="interrupt":
            return (kind,effective,trace)
        now=effective+cost
        if renew:
            deadline=now+budget
    return ("expired",max(now,deadline),trace)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    for renew in (False,True):
        print("renew" if renew else "absolute",run(**fixture(),renew=renew))
