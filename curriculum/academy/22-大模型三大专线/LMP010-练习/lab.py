"""A small reproducible, auditable, synthetic benchmark contract."""
import json
from collections import Counter

CONTRACT=dict(version="toy-1",clock="client-monotonic",unit="ms",start=0,stop=100,budget=30,
              success_kind="useful",cohort=["a","b","c","d"])
EVENTS=[
    ("a",0,"offered"),("a",2,"admitted"),("a",8,"visible"),("a",25,"useful"),("a",45,"complete"),
    ("b",10,"offered"),("b",12,"admitted"),("b",50,"abandon"),
    ("c",20,"offered"),("c",21,"reject"),
    ("d",90,"offered"),("d",91,"admitted"),("d",98,"visible"),
]
ORDER=dict(offered=0,admitted=1,visible=2,useful=3,complete=4,reject=4,abandon=4)
TERMINALS={"complete","reject","abandon"}

def audit(contract,events):
    required={"version":"toy-1","clock":"client-monotonic","unit":"ms","success_kind":"useful"}
    if any(contract.get(k)!=v for k,v in required.items()):raise ValueError("unmatched contract")
    start,stop,budget=(contract[k] for k in ("start","stop","budget"))
    if not (0<=start<stop and budget>0):raise ValueError("invalid window")
    cohort=contract["cohort"]
    if len(set(cohort))!=len(cohort):raise ValueError("duplicate ticket")
    timeline={k:{} for k in cohort}
    for k,t,stage in events:
        if k not in timeline or stage not in ORDER or stage in timeline[k] or not start<=t<stop:
            raise ValueError("invalid event")
        timeline[k][stage]=t
    rows=[]; verdicts=Counter()
    for k,stages in timeline.items():
        a=stages.get("offered")
        terminals=stages.keys() & TERMINALS
        seq=sorted(stages,key=ORDER.get)
        if (a is None or len(terminals)>1 or [stages[s] for s in seq]!=sorted(stages.values())
            or ("reject" in stages and len(stages)!=2)
            or ("admitted" not in stages and any(s in stages for s in ("visible","useful","complete")))
            or ("useful" in stages and "visible" not in stages)):
            raise ValueError("bad timeline")
        t=stages.get("useful")
        v="pass" if t is not None and t-a<=budget else "fail" if (t is not None or terminals or a+budget<stop) else "unknown"
        verdicts[v]+=1
        rows.append(dict(ticket=k,timeline={s:stages[s] for s in seq},
                         first_visible=stages["visible"]-a if "visible" in stages else None,
                         useful_latency=t-a if t is not None else None,
                         verdict=v))
    return dict(contract=contract,counts={k:verdicts[k] for k in ("pass","fail","unknown")},rows=rows)
if __name__=="__main__": print(json.dumps(audit(CONTRACT,EVENTS),indent=2))
