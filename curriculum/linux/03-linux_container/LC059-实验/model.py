import json
from pathlib import Path

KEY=("caption",8,"blue")
TIMES=(0,2,5)


def reconcile(f):
    used=f.get("already",1)
    if type(used) is not int or not 0<=used<=2:
        raise ValueError("recorded attempts")
    desired=f.get("desired",8)
    trace=[]
    replay_requests=[]
    end="open"
    for t,(generation,outcome,current) in zip(TIMES,f["snapshots"]):
        retry=False
        if desired!=KEY[1]:
            diff,decision="unknown","superseded"
        elif generation!=KEY[1]:
            diff,decision="unknown","hold"
            retry=True
        elif outcome=="applied" and current=="blue":
            diff,decision="equal","close"
        elif outcome=="not-applied" and current=="green":
            diff="different"
            if used>=2:
                decision="exhausted-actions"
            else:
                used+=1
                replay_requests.append([t,list(KEY),used])
                decision="propose-same-key"
                retry=True
        elif outcome=="unknown" or current is None:
            diff,decision="unknown","hold"
            retry=True
        else:
            diff,decision="unknown","conflict"
        trace.append([t,diff,decision,used])
        if not retry:
            end=decision
            break
        if t==TIMES[-1]:
            end="exhausted-observations"
    return dict(end=end,trace=trace,proposals=replay_requests,external_sends=0)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(reconcile(f)))
