import json
from pathlib import Path

def replay(capacity, reads):
    slots = []
    seen = set()
    rows = []
    for label in reads:
        evicted = None
        if label in slots:
            status, ticks = "hit", 1
            slots.remove(label)
        else:
            status, ticks = ("refetch",5) if label in seen else ("cold",3)
            if len(slots) == capacity:
                evicted = slots.pop(0)
        slots.append(label)
        seen.add(label)
        rows.append([status,evicted,ticks])
    return rows

def audit(case):
    left,right=case["pair"]
    if left["context"] != right["context"] or left["reads"] != right["reads"]:
        return "confounded",None,None,None
    if right["capacity"] != left["capacity"] + 1:
        return "wrong-contrast",None,None,None
    for item in (left,right):
        expected=replay(item["capacity"],item["reads"])
        if len(item["rows"]) != len(expected):
            return "incomplete",None,None,None
        if item["rows"] != expected:
            return "row-mismatch",None,None,None
    a,b=(sum(r[2] for r in item["rows"]) for item in (left,right))
    return ("model-no-difference" if a==b else "model-difference",a,b,b-a)

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in fixtures().items():
        print(name, *audit(case))
