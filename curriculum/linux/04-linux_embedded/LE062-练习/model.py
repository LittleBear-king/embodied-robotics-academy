"""Fictional retention predicates only; never mounts or inspects volumes."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")

def retention(before,after):
    old_root=after.get("previous_root",before["root"])
    current=after["root"]
    root="unknown" if current is None else "same" if current==old_root else "replaced"
    out=dict(root=root,cache="cleared",data="unknown",readable=None,durability="not_tested")
    volume=after["volume"]
    if volume is None:
        return out
    if volume!=before["volume"]:
        return out|dict(data="outside_view") if after.get("restore") is False else out
    if after.get("committed",before["committed"]) is not True:
        return out
    allowed=after.get("reads")
    fmt=after.get("data_format",before["format"])
    readable=None if allowed is None or fmt is None else fmt in allowed
    return out|dict(data="retained",readable=readable)

def write_plan(expected,area,actual,ready):
    if (area is not None and area!="data") or (actual is not None and actual!=expected) or ready is False:
        return "reject"
    if None in (area,actual,ready):
        return "unknown"
    return "qualified_location"

def report():
    d=json.loads(FIXTURE.read_text())
    return dict(events={k:retention(d["before"],v) for k,v in d["events"].items()},
                write=dict(ok=write_plan("V1","data","V1",True),
                           wrong=write_plan("V1","temp","V1",True),
                           wait=write_plan("V1","data","V1",None)))

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
