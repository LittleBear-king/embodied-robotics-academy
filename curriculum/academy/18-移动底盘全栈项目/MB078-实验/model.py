from pathlib import Path
import json


def fold(task,cards):
    phase="active"
    generation=0
    candidate=True
    root=None
    seen={}
    logs=[]
    def snapshot():
        return phase,generation,candidate,root
    for number,row in enumerate(cards,1):
        name,epoch,op,kind,payload=row
        before=snapshot()
        if (name,epoch)!=tuple(task):
            outcome="wrong task"
        elif op in seen:
            outcome="repeat" if seen[op]==(kind,payload) else "conflict"
        else:
            seen[op]=(kind,payload)
            if kind=="cancel":
                if phase=="active":
                    phase,candidate,root="canceling",False,op
                    outcome="accepted cancellation"
                else:
                    outcome="already in cancellation"
            elif kind=="confirm":
                if phase=="canceling" and payload==root:
                    phase="canceled"
                    outcome="accepted confirmation"
                else:
                    outcome="unmatched confirmation"
            elif kind in ("block","candidate"):
                if phase!="active":
                    outcome="task not active"
                elif type(payload) is not int or payload!=generation:
                    outcome="wrong generation"
                elif kind=="block" and candidate:
                    candidate=False
                    generation+=1
                    outcome="invalidate route"
                elif kind=="candidate" and not candidate:
                    candidate=True
                    outcome="accept candidate"
                else:
                    outcome="wrong route phase"
            else:
                raise ValueError("unknown classroom event")
        logs.append(dict(row=number,event=row,outcome=outcome,before=before,after=snapshot()))
    return dict(log=logs, final=snapshot())


if __name__=="__main__":
    fixture=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(fold(fixture["task"],fixture["cards"]),sort_keys=True))
