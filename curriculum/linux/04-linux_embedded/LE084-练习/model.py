from dataclasses import dataclass
import json
from pathlib import Path

@dataclass(frozen=True)
class State:
    phase:str="none"
    effect:int=0

def transition(f,s,event):
    kind,*args=event
    if kind=="restart":
        return s,"new-observer"
    if kind not in ("submit","stage","commit","receipt","uncertain") or len(args)!=3:
        raise ValueError("event")
    if tuple(args)!=(f["scope"],f["request"],f["value"]):
        return s,"identity-conflict"
    if kind=="uncertain":
        return State("ambiguous",s.effect),"evidence-gap"
    if s.phase=="ambiguous":
        return s,"evidence-gap"
    if s.phase=="committed":
        return s,(f["result"] if kind in ("submit","receipt") else "already-committed")
    if kind=="submit":
        return ((State("accepted",s.effect),"accepted") if s.phase=="none" else (s,"incomplete"))
    if kind=="stage" and s.phase=="accepted":
        return State("staged",s.effect),"staged"
    if kind=="stage" and s.phase=="staged":
        return s,"already-staged"
    if kind=="commit" and s.phase=="staged":
        return State("committed",s.effect+1),"committed"
    return s,"precondition-missing"

def replay(f,events):
    if any(not isinstance(f[key],str) or not f[key] for key in ("scope","request","value","result")):
        raise ValueError("contract")
    history=[]
    s=State()
    for e in events:
        s,label=transition(f,s,e)
        history.append(label)
    return dict(phase=s.phase,effect=s.effect,history=history,installed=False)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def event(f,k):
    return (k,f["scope"],f["request"],f["value"])

if __name__=="__main__":
    f=fixture()
    all_stages=[event(f,k) for k in ("submit","stage","commit")]
    print(json.dumps({f"cut-{i}":replay(f,all_stages[:i]+[("restart",)]+all_stages+[event(f,"receipt")])
                      for i in range(4)},sort_keys=True))
