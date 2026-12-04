import json
from pathlib import Path

def judge(c, now, duty, receipts):
    if type(now) is not int or now < c["base"]:
        raise ValueError("query time")
    seq, when = 0, c["base"]
    denied = 0
    for r in sorted(receipts,key=lambda v:v["seen"]):
        if r["seen"] > now:
            continue
        if (any(r[k]!=c[k] for k in ("epoch","stream","clock")) or r["ok"] is not True
            or any(type(r[k]) is not int for k in ("when","seen","seq"))
            or not when<=r["when"]<=r["seen"] or r["seq"]<=seq):
            denied+=1
            continue
        seq, when = r["seq"], r["when"]
    if duty=="idle":
        state="idle-confirmed"
    elif duty is None:
        state="duty-unknown"
    elif duty=="work":
        state="stalled" if now-when>c["limit"] else "within-window"
    else:
        raise ValueError("duty")
    return dict(status=state, seq=seq, when=when, age=now-when, rejected=denied)

def budget(c):
    raw=[c[k] for k in ("normal","notice","poll","restore","horizon")]
    if any(type(i) is not int or i<0 for i in raw):
        raise ValueError("budget")
    g,e,p,r,h=raw
    lo,hi=g+e,h-1-p-r
    compatible=list(range(lo,hi+1)) if lo<=hi else []
    return dict(lo=lo,hi=hi,feasible=compatible)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps(dict(states=[judge(f["context"],t,d,f["receipts"]) for t,d in f["snapshots"]],
                          budget=budget(f["budget"])),sort_keys=True))
