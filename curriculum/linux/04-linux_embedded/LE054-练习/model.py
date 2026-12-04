"""Synthetic evidence ledger only. Does not read or change real output trees."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")
ORDER={"package":0,"board":1,"display":2}

def merge(events,permits):
    available={tuple(x) for x in permits}
    current={}
    histories={}
    rank=-1
    for dest,owner,value in events:
        if owner not in ORDER or ORDER[owner]<rank:
            return "order",{},{}
        rank=ORDER[owner]
        if dest in current:
            edge=(dest,*current[dest],owner,value)
            if edge not in available:
                return "unauthorized",{},{}
            available.remove(edge)
        current[dest]=(owner,value)
        histories.setdefault(dest,[]).append((owner,value))
    if available:
        return "unused",{},{}
    return "ok",current,histories

def assess(card):
    state,final,history=merge(card["events"],card["permit"])
    if state!="ok":
        return {"status":"reject","why":state}
    rb=card["readback"]
    report={"history":history,"final":final,"status":"unknown","why":"no_readback"}
    if rb is None:
        return report
    if (rb["era"],rb["image"])!=(card["era"],card["image"]):
        return report|dict(status="reject",why="foreign")
    expected={key:value for key,(_,value) in final.items()}
    seen=rb["content"]
    if any(key not in expected or expected[key]!=value for key,value in seen.items()):
        return report|dict(status="reject",why="conflict")
    if not rb["full"]:
        return report|dict(why="partial")
    if expected!=seen:
        return report|dict(status="reject",why="missing")
    return report|dict(status="pass",why="matched")

def variants():
    b=json.loads(FIXTURE.read_text())
    es=b["events"]
    rb=b["readback"]
    cut={k:v for k,v in rb["content"].items() if k!="panel"}
    return dict(base=b,wrong_old=b|{"events":es[:1]+[["panel","package","other"]]+es[2:]},
                wrong_new=b|{"events":es[:2]+[["panel","board","other"]]+es[3:]},
                same_takeover=b|{"events":es+[["panel","display","panel2"]]},
                wrong_image=b|{"readback":rb|{"image":"old"}},
                absent=b|{"readback":None,"staging":rb},
                partial=b|{"readback":rb|{"full":False,"content":cut}},
                missing=b|{"readback":rb|{"content":cut}},
                contradiction=b|{"readback":rb|{"full":False,"content":rb["content"]|{"panel":"old"}}})

if __name__=="__main__":
    print(json.dumps({k:assess(v) for k,v in variants().items()},sort_keys=True))
