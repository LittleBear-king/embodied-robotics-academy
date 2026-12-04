"""Synthetic latency trace, no device or system interfaces."""
import json
from pathlib import Path
FIXTURE = Path(__file__).with_name("cases.json")

def first_poll(start,period,event,end=None):
    if period<=0 or (end is not None and event>=end):
        raise ValueError("invalid poll card")
    steps=max(0,-((start-event)//period))
    t=start+steps*period
    return t if end is None or t<end else None

def analyze(rows,clock,event):
    observed=[]
    low=[]
    high=[]
    for row in rows:
        if row is None:
            observed.append(False)
            low.append(None)
            high.append(None)
            continue
        a,b=row["window"]
        if row["clock"]!=clock or row["event"]!=event or a>b:
            return {"status":"reject"}
        low.append(a)
        high.append(b)
        observed.append(True)
    for i in range(1,len(rows)):
        old=low[i-1]
        if old is not None:
            low[i]=old if low[i] is None else max(old,low[i])
    for i in range(len(rows)-2,-1,-1):
        nxt=high[i+1]
        if nxt is not None:
            high[i]=nxt if high[i] is None else min(nxt,high[i])
    if any(a is not None and b is not None and a>b for a,b in zip(low,high)):
        return {"status":"reject"}
    def gap(i,j):
        if not observed[i] or not observed[j]:
            return None
        return max(0,low[j]-high[i]),high[j]-low[i]
    stages=[gap(i,i+1) for i in range(len(rows)-1)]
    main=[i for i,stage in enumerate(stages) if stage is not None and
          all(k==i or other is not None and stage[0]>other[1]
              for k,other in enumerate(stages))]
    return dict(status="full" if all(observed) else "partial",
                total=gap(0,len(rows)-1),stages=stages,dominant=main)

def budget(bound,limit):
    if bound is None:
        return "unknown"
    return "pass" if bound[1]<=limit else "fail" if bound[0]>limit else "unknown"

def report():
    d=json.loads(FIXTURE.read_text())
    result={}
    for name,patch in d["variants"].items():
        rows=[dict(clock=d["clock"],event=d["event"],window=w) for w in d["windows"]]
        for key,value in patch.items():
            i=int(key)
            rows[i]=None if value is None else (rows[i] | value if isinstance(value,dict)
                                                 else rows[i] | dict(window=value))
        result[name]=analyze(rows,d["clock"],d["event"])
    return result

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
