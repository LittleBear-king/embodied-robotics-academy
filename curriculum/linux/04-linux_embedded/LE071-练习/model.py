import json
from pathlib import Path

def simulate(c, mode):
    phase, period, deadline, horizon, cost = (c[k] for k in ("phase","period","deadline","horizon","cost"))
    steps=c["opportunities"]
    if (any(type(v) is not int for v in (phase,period,deadline,horizon,cost,*steps))
        or not 0<=phase<period or deadline<=0 or horizon<=0 or cost<=0
        or any(not 0<=t<horizon for t in steps) or steps!=sorted(set(steps))
        or mode not in ("fifo","latest")):
        raise ValueError("contract")
    releases=list(range(phase,horizon,period))
    events={r:dict(start=None,finish=None,result="unobserved") for r in releases}
    waiting=[]
    cursor=0
    occupied=0
    for t in steps:
        while cursor<len(releases) and releases[cursor]<=t:
            waiting.append(releases[cursor])
            cursor+=1
        if t<occupied or not waiting:
            continue
        if mode=="latest":
            for r in waiting[:-1]:
                events[r]["result"]="dropped"
            waiting=waiting[-1:]
        r=waiting.pop(0)
        end=t+cost
        occupied=end
        events[r]["start"]=t
        if end<=horizon:
            events[r]["finish"]=end
            events[r]["result"]="on-time" if end<=r+deadline else "late"
    counts={k:sum(v["result"]==k for v in events.values())
            for k in ("on-time","late","dropped","unobserved")}
    return dict(events=events,counts=counts)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({mode:simulate(f,mode) for mode in ("fifo","latest")},sort_keys=True))
