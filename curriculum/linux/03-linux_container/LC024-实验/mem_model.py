import json
from pathlib import Path

def review(case):
    levels=case["levels"]
    amount=case["request"]
    if set(levels) != {"parent","leaf"} or any("used" not in x or "hard" not in x or "notice" not in x for x in levels.values()):
        return "incomplete",(),()
    after={k:v["used"]+amount for k,v in levels.items()}
    denied=tuple(sorted(k for k,v in levels.items() if v["hard"]!="open" and after[k]>v["hard"]))
    if denied:
        return "model-rejected",denied,()
    alarms=tuple(sorted(k for k,v in levels.items() if v["notice"]!="open" and after[k]>v["notice"]))
    return "model-accepted",(),alarms

def delta(first,last):
    if first[:5]!=last[:5]:
        return "incompatible",None
    if first[5]>=last[5]:
        return "bad-stage",None
    if first[6]>last[6]:
        return "regressed",None
    return "delta",last[6]-first[6]

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    data=fixture()
    for name,case in data["charges"].items():
        print(name,*review(case))
    for name,case in data["counters"].items():
        print(name,*delta(*case))
