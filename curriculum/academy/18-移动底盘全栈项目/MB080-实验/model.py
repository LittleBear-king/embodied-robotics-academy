from collections import Counter
from pathlib import Path
import json

REQ={"A":{"position","identity"},"B":{"position","heading","sweep"}}
LIVE={"await A","await B"}


def play(case):
    task=case["task"],case["epoch"]
    cutoff,horizon=case["d"],case["H"]
    if type(cutoff) is not int or type(horizon) is not int or cutoff<=0 or horizon<0:
        raise ValueError("invalid classroom window")
    phase,root,seen_a="await A",None,False
    seen={}
    prev=-1
    log=[]
    for i,row in enumerate(case["cards"]):
        t,name,epoch,op,kind,data=row
        if type(t) is not int or not 0<=t<=horizon or t<prev:
            raise ValueError("invalid classroom event time")
        prev=t
        if t>=cutoff and phase in LIVE:
            log.append(dict(index=None,t=cutoff,decision="deadline",before=phase,after="timed out"))
            phase="timed out"
        before=phase
        if (name,epoch)!=task:
            note="wrong task"
        elif op in seen:
            note="repeat" if seen[op]==(t,kind,data) else "conflict"
        else:
            seen[op]=(t,kind,data)
            if kind not in (*REQ,"cancel","confirm"):
                raise ValueError("invalid classroom event")
            if phase=="canceling" and kind=="confirm" and data==root:
                phase,note="canceled","confirmation accepted"
            elif phase not in LIVE:
                note="inactive for event"
            elif kind=="cancel":
                phase,note,root="canceling","cancellation accepted",op
            elif kind=="confirm":
                note="unmatched confirmation"
            elif phase!="await "+kind:
                note="wrong station order"
            elif not REQ[kind].issubset(data):
                note="missing station evidence"
            elif kind=="A":
                phase,note,seen_a="await B","accepted A",True
            else:
                phase,note="delivered","accepted B"
        log.append(dict(index=i,event=row,decision=note,before=before,after=phase))
    if horizon>=cutoff and phase in LIVE:
        log.append(dict(index=None,t=cutoff,decision="deadline",before=phase,after="timed out"))
        phase="timed out"
    return dict(final=phase,cancel_root=root,accepted_A=seen_a,log=log)


def report(cases):
    result={}
    for c in cases:
        if c["id"] in result:
            raise ValueError("duplicate classroom case")
        result[c["id"]]=play(c)
    return dict(total=len(result),counts=dict(Counter(r["final"] for r in result.values())),cases=result)


if __name__=="__main__":
    print(json.dumps(report(json.loads(Path(__file__).with_name("cases.json").read_text())),sort_keys=True))
