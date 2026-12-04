import json
from pathlib import Path

def replay(events):
    phase="RUNNING"
    deadline=None
    tick=-1
    exit_value=None
    receipt=None
    rows=[]
    for t,op,gen,value in events:
        status=None
        if type(t) is not int or t<tick:
            status="CLOCK"
        else:
            tick=t
            if gen!="g1":
                status="STALE"
            elif op=="request":
                if phase!="RUNNING":
                    status="ORDER"
                elif type(value) is not int or value<=0:
                    status="BUDGET"
                else:
                    deadline=t+value
                    phase,status="WAITING","ACCEPTED"
            elif op=="deadline":
                if phase!="WAITING":
                    status="ORDER"
                elif t<deadline:
                    status="EARLY"
                else:
                    phase,status="OVERDUE","EXPIRED"
            elif op=="exit":
                if phase not in ("RUNNING","WAITING","OVERDUE"):
                    status="ORDER"
                elif type(value) is not int or not 0<=value<=255:
                    status="VALUE"
                else:
                    phase,status="STOPPED","EXIT_SEEN"
                    exit_value=value
            elif op=="cleanup":
                if phase!="STOPPED":
                    status="ORDER"
                elif value!="verified":
                    status="EVIDENCE"
                else:
                    phase,status="CLEAN","RECEIPT"
                    receipt=[gen,exit_value,t]
            else:
                raise ValueError("outside model")
        rows.append([phase,status])
    return [rows,exit_value,receipt]

def cases():
    rows=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for key,events,want in rows:
        yield key,replay(events),want

if __name__=="__main__":
    rows=list(cases())
    for key,got,want in rows:
        print(key,json.dumps(got),"PASS" if got==want else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
