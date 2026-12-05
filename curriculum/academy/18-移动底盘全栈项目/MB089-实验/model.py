from pathlib import Path
import json


def play(approved,events):
    desired=approved["B"]
    old=dict(approved["A"])
    stage={}
    state,active,token,good="preparing","A",None,False
    verdict=None
    log=[]
    for event in events:
        name,*args=event
        if name=="cut":
            if active=="B":
                verdict="confirmed B"
            elif old==approved["A"]:
                verdict="restorable A"
            else:
                verdict="needs review"
            state="closed"
            note=verdict
        elif state=="closed" or active=="B":
            note="terminal"
        elif name=="paper_missing_old":
            old.pop(args[0],None)
            note="old evidence absent"
        elif name=="put":
            role,value=args
            if state in ("preparing","sealed") and role in desired:
                stage[role]=value
                state,token,good="preparing",None,False
                note="placed paper role"
            else:
                note="not writable"
        elif name=="seal":
            if state=="preparing" and stage==desired:
                state,note="sealed","seal valid"
            else:
                note="seal refused"
        elif name=="trial":
            if state=="sealed" and old==approved["A"] and isinstance(args[0],str) and args[0]:
                state,token,good,note="trial",args[0],False,"trial registered"
            else:
                note="trial refused"
        elif name=="health":
            if state=="trial" and args[0]==token and type(args[1]) is bool:
                good=args[1]
                note="health pass" if good else "health fail"
            else:
                note="unmatched health"
        elif name=="confirm":
            if state=="trial" and args[0]==token and good and stage==desired:
                active,state,note="B","confirmed","confirmation accepted"
            else:
                note="confirmation refused"
        else:
            raise ValueError("unknown paper event")
        log.append(dict(event=event,confirmed=active,state=state,reason=note))
    return dict(confirmed=active,state=state,recovery=verdict,history=log)


if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({c["id"]:play(data["approved"],c["events"]) for c in data["scenarios"]},sort_keys=True))
