import json
from pathlib import Path

PRE={"create":"ABSENT","start":"CREATED","delete":"STOPPED"}
POST={"create":"CREATED","start":"RUNNING","delete":"ABSENT"}

def replay(events):
    phase="ABSENT"
    generation=pending=exit_value=None
    used=set()
    tickets=set()
    receipts=[]
    notes=[]
    for action,gen,key,value in events:
        disposition=None
        if action in PRE:
            if pending is not None or phase!=PRE[action]:
                disposition="ORDER"
            elif (gen,key) in tickets or (gen in used if action=="create" else gen!=generation):
                disposition="IDENTITY"
            else:
                pending=(action,gen,key)
                tickets.add((gen,key))
                disposition="SUBMITTED"
        elif action=="complete":
            if pending is None or pending[1:]!=(gen,key):
                disposition="UNMATCHED"
            elif type(value) is not int:
                disposition="INVALID"
            else:
                op,_,_=pending
                pending=None
                disposition="DONE" if value==0 else "FAILED"
                if value==0:
                    phase=POST[op]
                    if op=="create":
                        used.add(gen)
                        generation,exit_value=gen,None
                    elif op=="delete":
                        receipts.append([gen,key,exit_value])
                        generation,exit_value=None,None
        elif action=="exit":
            if gen!=generation or generation is None:
                disposition="UNMATCHED"
            elif phase!="RUNNING" or pending is not None or type(value) is not int or not 0<=value<=255:
                disposition="ORDER_OR_VALUE"
            else:
                phase,exit_value="STOPPED",value
                disposition="EXIT"
        else:
            raise ValueError("outside model")
        notes.append([phase,disposition])
    return [notes,generation,exit_value,receipts]

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name,events,want in data:
        yield name,replay(events),want

if __name__=="__main__":
    rows=list(cases())
    for name,a,b in rows:
        print(name,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
