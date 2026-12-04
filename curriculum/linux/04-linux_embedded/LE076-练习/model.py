from collections import Counter
from itertools import combinations
import json
from pathlib import Path

def peak(group):
    marks=Counter()
    for x in group:
        marks[x["begin"]]+=x["mem"]
        marks[x["end"]]-=x["mem"]
    water=highest=0
    for t in sorted(marks):
        water+=marks[t]
        highest=max(highest,water)
    return highest

def admit(f):
    h,bc,bm=(f[k] for k in ("horizon","cpu","mem"))
    tasks=f["tasks"]
    if any(type(x) is not int or x<0 for x in (h,bc,bm)) or h==0:
        raise ValueError("budget")
    if len(tasks)>12:
        raise ValueError("paper-only search bound")
    seen=set()
    for x in tasks:
        if (not isinstance(x["id"],str) or not x["id"] or x["id"] in seen
            or type(x["critical"]) is not bool
            or any(type(x[k]) is not int or x[k]<0 for k in ("cpu","mem","begin","end"))
            or not x["begin"]<x["end"]<=h):
            raise ValueError("task contract")
        seen.add(x["id"])
    best=None
    for n in range(len(tasks)+1):
        for group in combinations(tasks,n):
            cpu=sum(x["cpu"] for x in group)
            if cpu>bc:
                continue
            mem=peak(group)
            if mem>bm:
                continue
            crit=sum(x["critical"] for x in group)
            ids=tuple(sorted(x["id"] for x in group))
            key=(-crit,-(n-crit),cpu,ids)
            if best is None or key < best[0]:
                best=(key,cpu,mem,crit,ids)
    _,cpu,mem,crit,ids=best
    total=sum(x["critical"] for x in tasks)
    label="no-critical-request" if total==0 else ("all-critical-planned" if crit==total else
        ("partial-critical-plan" if crit else "no-critical-plan"))
    return {"kept":list(ids),"unselected":sorted(seen-set(ids)),"cpu":cpu,"peak":mem,
            "critical_coverage":[crit,total],"label":label,"runtime_verified":False}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({"base":admit(f),"extra_mem":admit(f|dict(mem=11))},sort_keys=True))
