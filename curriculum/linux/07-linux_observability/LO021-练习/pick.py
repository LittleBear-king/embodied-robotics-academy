"""Synthetic event matching only. No host system, probes, or external input."""
import json
from itertools import product
from sys import argv

PLANNED=("fiction-view@2","duck-worker@3")
STARTS={"wakeup","wakeup_new","runnable_return"}
def decide(events, full=True, continuity=True):
    prev=-1
    if not continuity:
        return ["unknown","coverage"]
    selected=[]
    for tick,kind,view,who in events:
        if type(tick) is not int or tick<=prev:
            return ["unknown","order"]
        prev=tick
        if (view,who)!=PLANNED:
            continue
        selected.append((tick,kind))
    starts=[(t,k) for t,k in selected if k in (STARTS if full else {"wakeup"})]
    ends=[t for t,k in selected if k=="run"]
    if len(starts)!=1 or len(ends)!=1 or ends[0]<=starts[0][0]:
        return ["unknown","endpoints"]
    tick,kind=starts[0]
    return ["known",kind,ends[0]-tick]

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    def row(t, kind, view=PLANNED[0], who=PLANNED[1]):
        return t,kind,view,who
    examples={
        "wake_only":[decide([row(4,"wakeup"), row(9,"run")],False),decide([row(4,"wakeup"), row(9,"run")])],
        "new":[decide([row(4,"wakeup_new"), row(9,"run")],False),decide([row(4,"wakeup_new"), row(9,"run")])],
        "runnable_return":[decide([row(4,"runnable_return"), row(9,"run")],False),decide([row(4,"runnable_return"), row(9,"run")])],
        "sleep":[decide([row(4,"sleep_out"), row(9,"run")])],
        "wrong_instance":[decide([row(4,"wakeup",who="duck-worker@4"),row(9,"run")])],
        "wrong_view":[decide([row(4,"wakeup",view="fiction-view@9"),row(9,"run")])],
        "gap":[decide([row(4,"wakeup"),row(9,"run")],continuity=False)],
        "multiple":[decide([row(4,"wakeup"),row(5,"runnable_return"),row(9,"run")])],
        "reverse":[decide([row(4,"run"),row(9,"wakeup")])],
        "wrong_order":[decide([row(9,"wakeup"),row(4,"run")])],
    }
    unknown=["unknown","endpoints"]
    need(examples["wake_only"]==[["known","wakeup",5]]*2,"ordinary")
    need(examples["new"]==[unknown,["known","wakeup_new",5]],"new")
    need(examples["runnable_return"]==[unknown,["known","runnable_return",5]],"return")
    need(all(examples[k]==[unknown] for k in ("sleep","wrong_instance","wrong_view","multiple","reverse")),"negative")
    need(examples["gap"]==[["unknown","coverage"]] and examples["wrong_order"]==[["unknown","order"]],"provenance")
    candidates=["wakeup","wakeup_new","runnable_return","sleep_out",None]
    grids=0
    for kind,scope,epoch,end,covered,full,lead in product(candidates,range(2),range(2),range(2),range(2),range(2),range(2)):
        seq=[]
        if kind is not None:
            seq.append(row(4,kind,PLANNED[0] if scope else "other",PLANNED[1] if epoch else "other"))
        if end:
            seq.append(row(9,"run"))
        if lead:
            seq.insert(0,row(1,"noise",who="other"))
        r=decide(seq,bool(full),bool(covered))
        if not covered:
            expected=["unknown","coverage"]
        elif scope and epoch and end and (kind=="wakeup" or full and kind in ("wakeup_new","runnable_return")):
            expected=["known",kind,5]
        else:
            expected=unknown
        need(r==expected,"grid")
        grids+=1
    return {"examples":examples,"grids":grids,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
