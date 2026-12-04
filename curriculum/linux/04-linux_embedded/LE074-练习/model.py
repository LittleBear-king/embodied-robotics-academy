import json
from pathlib import Path

def run(c, inherit):
    work={k:c[k] for k in ("low","medium","high","urgent")}
    released={"low":0,"medium":1,"high":2,"urgent":c["urgent_release"]}
    priorities={"low":1,"medium":2,"high":3,"urgent":4}
    if (any(type(v) is not int or v<0 for v in (*work.values(),*released.values()))
        or work["low"]<1 or work["high"]<1 or type(c["deadline"]) is not int
        or c["deadline"]<1 or type(inherit) is not bool):
        raise ValueError("contract")
    end=max(released.values())+sum(work.values())+1
    owner=True
    high_request=None
    unlock=None
    done={}
    timeline=[]
    for t in range(end):
        ready={k for k in work if work[k] and released[k]<=t}
        if "high" in ready and owner and ("urgent" not in ready):
            high_request=t if high_request is None else high_request
        if owner:
            ready.discard("high")
        if not ready:
            timeline.append("idle")
            continue
        score=priorities.copy()
        if inherit and owner and high_request is not None:
            score["low"]=score["high"]
        k=max(ready,key=lambda x:score[x])
        timeline.append(k)
        work[k]-=1
        if work[k]==0:
            done[k]=t+1
            if k=="low":
                owner=False
                unlock=t+1
        if not any(work.values()):
            break
    return dict(trace=timeline, unlock=unlock, request=high_request,finish=done["high"],
                response=done["high"]-2,
                blocked=0 if high_request is None else unlock-high_request,
                met=done["high"]-2<=c["deadline"])

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    c=fixture()
    print(json.dumps({"baseline":run(c,False),"inherit":run(c,True),
                      "urgent":run(c|dict(urgent=2),True)},sort_keys=True))
