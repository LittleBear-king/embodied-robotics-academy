from collections import Counter
from itertools import permutations
from pathlib import Path
import json

def replay(start, default_cap, events, order):
    live, cap, count = set(start), default_cap, Counter()
    peak = len(live)
    for i in order:
        _, kind, value = events[i]
        if kind == "exit":
            if value not in live:
                count["unmatched"] += 1
                continue
            live.remove(value)
            count["exit"] += 1
        elif kind == "enter":
            if value in live:
                count["duplicate"] += 1
            elif len(live) >= cap:
                count["blocked"] += 1
            else:
                live.add(value)
                count["enter"] += 1
        elif kind == "policy":
            cap = value
        else:
            raise ValueError("bad event")
        peak = max(peak,len(live))
    return (len(live), peak, *(count[k] for k in
            ("enter","exit","blocked","duplicate","unmatched")), cap)

def variants(case):
    events=case["events"]
    names=[e[0] for e in events]
    if len(events)>7 or len(names)!=len(set(names)):
        raise ValueError("paper model: invalid batch")
    if len(set(case["start"])) != len(case["start"]):
        raise ValueError("duplicate initial identity")
    if type(case["cap"]) is not int or case["cap"]<0:
        raise ValueError("invalid initial limit")
    for _,kind,value in events:
        if kind=="policy" and (type(value) is not int or value<0):
            raise ValueError("invalid changed limit")
    index={name:i for i,name in enumerate(names)}
    edges=[(index[a],index[b]) for a,b in case["before"]]
    result=set()
    for seq in permutations(range(len(events))):
        pos={e:i for i,e in enumerate(seq)}
        if all(pos[a]<pos[b] for a,b in edges):
            result.add(replay(case["start"],case["cap"],events,seq))
    return sorted(result)

def rows():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for c in data:
        yield c["label"], variants(c), [tuple(x) for x in c["expect"]]

if __name__=="__main__":
    result=list(rows())
    for name,got,want in result:
        print(name, "CONFLICT" if not got else "FIXED" if len(got)==1 else "MULTIPLE", got,
              "PASS" if got==want else "FAIL")
    raise SystemExit(any(got!=want for _,got,want in result))
