import json
from pathlib import Path

def replay(base, events):
    epoch=None
    t=-1
    phases=set()
    loss_count=0
    orderly_count=0
    closed=False
    pending={}
    durable={base}
    picked=None
    rejected=0
    for kind,key,when in events:
        if type(key) is not int or type(when) is not int or when<=t:
            raise ValueError("event order")
        t=when
        if kind=="start":
            if epoch is not None and key<=epoch:
                raise ValueError("epoch")
            epoch=key
            closed=False
            phases.clear()
            pending.clear()
            picked=None
            continue
        if epoch is None or closed:
            rejected+=1
            continue
        if kind in {"intent","drained","exit","loss"}:
            if key!=epoch:
                rejected+=1
                continue
            if kind=="loss":
                loss_count+=1
                closed=True
            elif kind=="intent" or (kind=="drained" and "intent" in phases):
                phases.add(kind)
            elif kind=="exit":
                orderly_count+=int("drained" in phases)
                closed=True
            else:
                rejected+=1
        elif kind=="offer" and key>max(durable) and key not in pending:
            pending[key]="offered"
        elif kind=="file" and pending.get(key)=="offered":
            pending[key]="file"
        elif kind=="entry" and pending.get(key)=="file":
            durable.add(key)
            pending.pop(key)
        elif kind=="read" and key in durable:
            picked=key
            loss_count=0 if picked>base else loss_count
        else:
            rejected+=1
    return dict(durable=sorted(durable), picked=picked, losses_since_new_read=loss_count,
                orderly_exits=orderly_count, rejected=rejected)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({n:replay(f["base"],e) for n,e in f["cases"].items()},sort_keys=True))
