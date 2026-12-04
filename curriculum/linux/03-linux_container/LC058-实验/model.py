import json
from pathlib import Path

EVENTS = Path(__file__).with_name("cases.json")


def fold(rows):
    target, observed, pending, attempt = None, None, None, 0
    phases=[]
    for seq, _, kind, value in rows:
        if kind=="wish" and target is None and value in ("blue","green"):
            target=value
        elif kind=="seen" and target is not None and pending is None and value in ("blue","green"):
            observed=value
        elif kind=="request" and target is not None and observed!=target and pending is None and type(value) is int and value==attempt+1 and value<=2:
            pending=value
            attempt=value
            observed=None
        elif kind=="retryable" and pending is not None and type(value) is int and value==pending:
            pending=None
            observed=None
        elif kind=="confirm" and pending is not None and value==[pending,target]:
            pending=None
            observed=target
        else:
            raise ValueError("event contract")
        difference=("unknown" if target is None or observed is None else
                    "equal" if target==observed else "different")
        phases.append([seq,kind,target,observed,attempt,pending,difference])
    return [target,observed,attempt,pending],phases


def replay(group, end, checkpoint, rows):
    stable={}
    for row in rows:
        seq,g,_,_=row
        if g!=group or type(seq) is not int or seq<1:
            return {"status":"reject-identity","outputs":0}
        if seq not in stable:
            stable[seq]=row
        elif stable[seq]!=row:
            return {"status":"reject-conflict","outputs":0}
    prefix=[]
    for k in range(1,end+1):
        if k not in stable:
            break
        prefix.append(stable[k])
    try:
        state,phases=fold(prefix)
        if checkpoint:
            n,at=checkpoint
            if not 0<=n<=len(prefix):
                return {"status":"unverified-checkpoint","outputs":0}
            if fold(prefix[:n])[0]!=at:
                return {"status":"reject-checkpoint","outputs":0}
    except ValueError:
        return {"status":"reject-event","outputs":0}
    if len(prefix)<end:
        status="gap"
    elif state[3] is not None:
        status="pending-receipt"
    elif state[0] is not None and state[0]==state[1]:
        status="equal"
    elif state[2]>=2:
        status="exhausted"
    else:
        status="open"
    return {"status":status,"confirmed_through":len(prefix),"state":state,
            "phases":phases,"outside":sorted(k for k in stable if k>end),"outputs":0}


def load():
    return json.loads(EVENTS.read_text(encoding="utf-8"))


def examples():
    data=load()
    for c in data["cases"]:
        rows=[]
        for k in c["order"]:
            rows.append(data["base"][k-1][:])
        if "extra" in c:
            rows.append(c["extra"])
        yield c, rows


if __name__=="__main__":
    for c,rows in examples():
        print(c["name"],json.dumps(replay(8,c["end"],c.get("cp"),rows)))
