from dataclasses import dataclass
import json
from pathlib import Path

@dataclass(frozen=True)
class State:
    remaining:int
    issued:int=0
    live:int|None=None
    confirmed:bool=False

def step(c,s,event):
    kind,*args=event
    if kind=="end":
        return State(s.remaining,s.issued,None,s.confirmed),"ended"
    if kind=="choose":
        if s.confirmed:
            return s,"B-confirmed"
        if s.live is not None:
            return s,"B-in-flight"
        if c["candidate_eligible"] and s.remaining>0:
            k=s.issued+1
            return State(s.remaining-1,k,k,False),"B-trial"
        return s,("A-fallback" if c["fallback_eligible"] else "no-qualified-slot")
    if kind=="health":
        scope,gen,image,ticket,healthy=args
        if (scope!=c["candidate"] or type(gen) is not int or gen!=c["gen"]
            or image!=c["image"] or type(ticket) is not int or s.live!=ticket
            or not c["candidate_eligible"] or healthy is not True):
            return s,"health-not-accepted"
        return State(s.remaining,s.issued,None,True),"health-accepted"
    raise ValueError("event")

def replay(c,events):
    if type(c["limit"]) is not int or not 0<=c["limit"]<=12:
        raise ValueError("paper limit")
    if c["candidate"]!="B" or c["fallback"]!="A":
        raise ValueError("paper roles")
    if type(c["candidate_eligible"]) is not bool or type(c["fallback_eligible"]) is not bool:
        raise ValueError("boolean eligibility")
    s=State(c["limit"])
    history=[]
    for event in events:
        s,k=step(c,s,event)
        history.append(k)
    return dict(state=s.__dict__,history=history,board="not-tested")

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    c=fixture()
    prefix=[("choose",),("end",),("choose",),("health","B",7,"paper-B",1,True)]
    print(json.dumps({
        "exhausted":replay(c,prefix+[("end",),("choose",)]),
        "last_ticket":replay(c,prefix+[("health","B",7,"paper-B",2,True),("end",),("choose",)])},sort_keys=True))
