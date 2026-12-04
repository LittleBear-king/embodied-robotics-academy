import json
from pathlib import Path

TARGETS={"desk":("album","root"),"note":("card","desk"),"side":("shelf","root")}

def replay(plan,events):
    active=[]
    receipt=[]
    state="NEW"
    traces=[]
    correct=(len(plan)==len(set(plan)) and all(k in TARGETS for k in plan)
             and all(TARGETS[k][1]=="root" or TARGETS[k][1] in plan[:i]
                     for i,k in enumerate(plan)))
    for action,gen,entry,evidence in events:
        if gen!="round-a":
            result="IDENTITY"
        elif action=="validate" and state=="NEW":
            state,result=("VALIDATED","OK") if correct else ("NEW","PLAN")
        elif action=="stage" and state in ("VALIDATED","STAGING"):
            if len(active)>=len(plan) or entry!=plan[len(active)]:
                result="ORDER"
            elif evidence!="ok":
                state,result="PARTIAL","STAGE_ERROR"
            else:
                active.append(entry)
                state,result="STAGING","OK"
        elif action=="commit" and state in ("VALIDATED","STAGING"):
            if len(active)!=len(plan):
                result="ORDER"
            elif evidence!="observed":
                result="EVIDENCE"
            else:
                state,result="ACTIVE","OK"
        elif action=="cleanup" and state in ("VALIDATED","STAGING","PARTIAL","ACTIVE","CLEANING"):
            if evidence!="released":
                result="EVIDENCE"
            elif active and entry==active[-1]:
                active.pop()
                receipt.append(entry)
                state,result=("CLEANING" if active else "CLEAN"),"RECEIPT"
            elif not active and entry is None:
                state,result="CLEAN","EMPTY_RECEIPT"
            else:
                result="ORDER"
        else:
            result="ORDER"
        traces.append([state,result])
    return [traces,active,receipt,["root"]]

def cases():
    rows=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    yield from ((n,replay(p,e),want) for n,p,e,want in rows)

if __name__=="__main__":
    rows=list(cases())
    for n,a,b in rows:
        print(n,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
