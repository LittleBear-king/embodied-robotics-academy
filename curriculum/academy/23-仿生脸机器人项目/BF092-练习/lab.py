"""Synthetic exposure ledger, no real time, materials or hardware."""
import argparse
import json
from pathlib import Path

PLAN=dict(action="paper-loop-v1", points=[0,40,80,120], rest=5,
          measures=["peak","residual","reference"], unit="paper-cell")
UNITS={"a1":"paper-A","a2":"paper-A","b1":"paper-B","b2":"paper-B"}


def row(n, peak, residual, ref=0, rest=5, action="paper-loop-v1"):
    return dict(n=n,peak=peak,residual=residual,reference=ref,rest=rest,action=action)


def ledger():
    return [
        ("a1","paper-A",[row(0,10,0),row(40,9,1),row(80,8,1),row(120,7,2)]),
        ("a2","paper-A",[row(0,11,0),row(40,10,1),row(80,9,1),row(120,8,1)]),
        ("b1","paper-B",[row(0,12,0),row(40,12,1),row(80,11,1),row(120,10,2)]),
        ("b2","paper-B",[row(0,8,0),row(40,8,0),row(80,7,1)]),
        ("a1","paper-B",[row(0,10,0),row(40,9,1)]),
        ("a1","paper-A",[row(0,10,0),row(40,9,1,rest=3)]),
        ("a1","paper-A",[row(0,10,0),row(40,9,1,action="paper-fast")]),
        ("a1","paper-A",[row(0,10,0),row(40,9,1,ref=2)]),
        ("a1","paper-A",[row(0,10,0),row(40,None,1)]),
        ("a1","paper-A",[row(0,10,0),row(80,8,1)]),
        ("a1","paper-A",[row(0,10,0),row(40,9,1),row(40,9,1)]),
    ]


def assess(unit, batch, rows):
    if UNITS.get(unit)!=batch:
        return dict(status="BATCH_MISMATCH", exposure=None, values=None, event_interval=None)
    ns=[r["n"] for r in rows]
    if not ns or ns!=PLAN["points"][:len(ns)]:
        return dict(status="COUNT_INVALID", exposure=None, values=None, event_interval=None)
    prefix=[]
    for r in rows:
        if (r["action"]!=PLAN["action"] or r["rest"]!=PLAN["rest"] or
            r["reference"]!=0 or any(type(r[k]) is not int for k in ("peak","residual"))):
            return dict(status="OBSERVATION_INVALID", exposure=prefix[-1]["n"] if prefix else None,
                        values=None,event_interval=None)
        prefix.append(r)
    loss=[rows[0]["peak"]-r["peak"] for r in rows]
    growth=[r["residual"]-rows[0]["residual"] for r in rows]
    first=next((i for i,(x,y) in enumerate(zip(loss,growth)) if x>=3 and y>=2),None)
    return dict(status="DEMO_EVENT" if first is not None else "NO_EVENT_THROUGH",
                exposure=ns[-1],values=dict(loss=loss,growth=growth),
                event_interval=[ns[first-1], ns[first]] if first is not None else None)


def report():
    names=("a1","a2","b1","b2","wrong_batch","short_rest","other_action",
           "reference_shift","empty","missing_count","duplicate_count")
    records=[dict(case=k,unit=u,batch=b,rows=r,**assess(u,b,r))
             for k,(u,b,r) in zip(names,ledger())]
    groups={}
    for b in ("paper-A","paper-B"):
        valid=[r for r in records[:4] if r["batch"]==b]
        common=min(r["exposure"] for r in valid)
        pos=PLAN["points"].index(common)
        groups[b]=dict(units=[r["unit"] for r in valid], common=common,
                       paired_loss=[r["values"]["loss"][pos] for r in valid],
                       observed_events=sum(r["status"]=="DEMO_EVENT" for r in valid))
    return dict(contract="BF092-synthetic-v1", plan=PLAN, records=records, groups=groups)


def encode(x):
    return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    raw=encode(report())
    if a.new_dir is None:
        print(raw.decode(),end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_bytes(raw)
        for b in ("paper-A","paper-B"):
            records=[r for r in report()["records"] if r["batch"]==b]
            (a.new_dir/(b+".json")).write_bytes(encode(records))
