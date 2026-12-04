import json
from pathlib import Path

SUPPORTED={"monotonic","boottime"}

def reading(model, row):
    boot, source, clock, epoch, sample = row
    if boot != model["boot"] or source not in model["views"]:
        return ("unknown-identity",None)
    if clock not in SUPPORTED | {"realtime"}:
        return ("out-of-model",None)
    values=model["samples"].get(sample,{})
    if clock not in values:
        return ("missing-sample",None)
    if clock=="realtime":
        return ("unchanged-by-offset",values[clock])
    offsets=model["views"][source].get(epoch,{})
    if clock not in offsets:
        return ("missing-offset",None)
    return ("shifted",values[clock]+offsets[clock])

def elapsed(model, pair):
    start,stop=pair
    if start[:4]!=stop[:4]:
        return ("incompatible-pair",None)
    a,x=reading(model,start)
    b,y=reading(model,stop)
    if x is None or y is None:
        return ("missing-reading",None)
    if start[2] not in SUPPORTED:
        return ("not-elapsed-model",None)
    if y < x:
        return ("reversed-samples",None)
    return ("elapsed", y-x)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    data=fixture()
    for name,row in data["reads"].items():
        print(name,*reading(data,row))
    for name,pair in data["pairs"].items():
        print(name,*elapsed(data,pair))
