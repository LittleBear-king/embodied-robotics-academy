import json
from pathlib import Path

def replay(parent,events):
    phase="EMPTY"
    wanted=None
    observed=None
    receipt=None
    trace=[]
    for action,gen,value in events:
        if gen!="g1":
            result="IDENTITY"
        elif action=="request" and phase=="EMPTY":
            if type(value) is not int or value<=0:
                result="VALUE"
            else:
                wanted=value
                phase,result="PLANNED","ACCEPT"
        elif action=="apply" and phase=="PLANNED":
            if value=="unavailable":
                result="UNAVAILABLE"
            elif value!="ok":
                result="APPLY_ERROR"
            else:
                phase,result="APPLIED","ACK"
        elif action=="observe" and phase=="APPLIED":
            if type(value) is not int or value<=0:
                result="EVIDENCE"
            elif value!=wanted:
                result="MISMATCH"
            else:
                observed=[value,min(value,parent)]
                phase,result="VERIFIED","BOUND"
        elif action=="start" and phase=="VERIFIED":
            phase,result="RUNNING","ACCEPT"
        elif action=="stop" and phase=="RUNNING":
            phase,result="STOPPED","OBSERVED"
        elif action=="cleanup" and phase in ("APPLIED","VERIFIED","STOPPED"):
            if value!="private-cleared":
                result="EVIDENCE"
            else:
                receipt=[gen,"private-lease"]
                phase,result="CLEAN","RECEIPT"
        else:
            result="ORDER"
        trace.append([phase,result])
    return [trace,wanted,observed,receipt,"shared-parent-retained"]

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for n,parent,events,want in data:
        yield n,replay(parent,events),want

if __name__=="__main__":
    rows=list(cases())
    for n,a,b in rows:
        print(n,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
