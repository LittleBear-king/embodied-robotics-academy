"""Checks made-up external package records, not a build or installer."""
import hashlib
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")
STEPS=("fetch","extract","patch1","patch2","configure","build","install")

def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def fingerprint(record):
    return digest(json.dumps(record,sort_keys=True,separators=(",",":")))

def merge(answers):
    return "reject" if False in answers else "unknown" if None in answers else "pass"

def phase(events,complete,identity,era):
    actual=tuple(e[0] for e in events)
    if actual!=STEPS[:len(actual)]:
        return False
    if any((event_era,fp)!=(era,identity) for _,event_era,fp in events):
        return False
    if actual==STEPS:
        return True
    return False if complete else None

def inspect(c):
    i=c["input"]
    pairs=zip(("source","license","p1","p2"),(i["source"],i["license"],*i["patches"]))
    gates={k: None if k not in c["raw"] else digest(c["raw"][k])==expected for k,expected in pairs}
    gates["dependencies"]=False if False in c["ready"].values() else (
        True if all(c["ready"].get(dep) is True for dep in i["deps"]) else None)
    gates["phases"]=phase(c["events"],c["complete"],fingerprint(i),c["era"])
    gates["install"]=None if c["output"] is None else c["output"]==i["install"]
    return dict(status=merge(list(gates.values())),gates=gates,product="not_tested")

def cases():
    b=json.loads(FIXTURE.read_text())
    part=b|{"events":b["events"][:-1],"output":None}
    seq=b["events"]
    return dict(base=b,source=b|{"raw":b["raw"]|{"source":"toy source\n"}},
        missing_license=b|{"raw":{k:v for k,v in b["raw"].items() if k!="license"}},
        partial=part|{"complete":False},truncated=part,
        reversed_patches=b|{"events":seq[:2]+[seq[3],seq[2]]+seq[4:]},
        target=b|{"input":b["input"]|{"target":"arch-B"}},
        wait_dep=b|{"ready":{"generator":True}},
        wrong_destination=b|{"output":"host/diagnostic"})

if __name__=="__main__":
    print(json.dumps({k:inspect(v) for k,v in cases().items()},sort_keys=True))
