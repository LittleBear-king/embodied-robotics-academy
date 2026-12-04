import json
from pathlib import Path

def replay(limit,budget,rows):
    if any(type(x) is not int or x<1 for x in (limit,budget)):
        raise ValueError("policy")
    active=pending=0
    result=[]
    for arrival,finished,fault in rows:
        if (any(type(x) is not int or x<0 for x in (arrival,finished))
                or type(fault) is not bool or finished>active):
            raise ValueError("record")
        pending+=arrival
        active-=finished
        accepted=0
        while accepted<budget and active<limit:
            if fault:
                status="backoff"
                break
            if not pending:
                status="wait-ready"
                break
            pending-=1
            active+=1
            accepted+=1
        else:
            status=("wait-capacity" if active==limit else "reschedule")
        result.append((status,accepted,pending,active))
    return result

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    for i,row in enumerate(replay(**fixture())):
        print(i,*row)
