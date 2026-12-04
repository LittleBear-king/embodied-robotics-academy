import json
from pathlib import Path

KINDS={"ready","serve","timer","submit","cancel","complete","freeze"}

def evaluate(target,deadline,end,events):
    if not isinstance(target,str) or not target or not all(type(x) is int and x>=0 for x in (deadline,end)):
        raise ValueError("contract")
    prev=-1
    for at,epoch,kind,value in events:
        if (type(at) is not int or at<=prev or not isinstance(epoch,str) or not epoch or kind not in KINDS
                or not (type(value) is int and value>0 if kind=="timer" else
                        value is None if kind=="freeze" else isinstance(value,str) and bool(value))):
            raise ValueError("row")
        prev=at
    ready={}
    served={}
    ticks=0
    job=None
    cancel=False
    complete=None
    frozen=False
    outside=foreign=0
    issues=[]
    for at,epoch,kind,value in events:
        if at>=end:
            outside+=1
            continue
        if epoch!=target:
            foreign+=1
            continue
        if frozen:
            issues.append("post-freeze")
            continue
        if kind=="ready":
            ready.setdefault(value,at)
        elif kind=="serve":
            if value not in ready:
                issues.append("service-without-ready")
            else:
                wait=at-ready.pop(value)
                served[value]=max(wait,served.get(value,0))
                if wait>4 and "fairness-budget" not in issues:
                    issues.append("fairness-budget")
        elif kind=="timer":
            ticks+=value
        elif kind=="submit":
            if job is not None:
                issues.append("duplicate-submit")
            else:
                job=value
        elif kind=="cancel":
            if job!=value or cancel:
                issues.append("cancel-reference")
            else:
                cancel=True
        elif kind=="complete":
            if job!=value or complete is not None:
                issues.append("completion-reference")
            else:
                complete=at
        else:
            frozen=True
    remaining=sorted(ready)
    missing=[]
    if remaining or not served:
        missing.append("ready-debt")
    if job is None or complete is None:
        missing.append("original-terminal")
    if not cancel:
        missing.append("cancel-receipt")
    if not ticks:
        missing.append("timer-receipt")
    if not frozen:
        missing.append("freeze")
    return {"verdict":"reject" if issues else "hold" if missing else "accept",
            "issues":issues,"missing":missing,"served":served,"ticks":ticks,
            "adoption":"unproved" if complete is None else "in-window" if complete<deadline else "late",
            "foreign":foreign,"outside":outside}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for end in (11,12,15):
        print(end,evaluate(**dict(f,end=end)))
    corrected=[list(r) for r in f["events"]]
    corrected[8][0]=6
    corrected.sort()
    print("control",evaluate(**dict(f,events=corrected)))
