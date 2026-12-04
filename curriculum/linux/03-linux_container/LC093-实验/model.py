"""Synthetic resource observations, never reads or changes system counters."""
import json
from pathlib import Path

FIELDS=("high","max","oom","killed")

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def compare(expected, start, stop):
    if start["id"] != expected or stop["id"] != expected:
        return "foreign",None,None
    numbers=[s[k] for s in (start,stop) for k in ("tick","usage","limit")]
    if any(type(v) is not int or v<0 for v in numbers) or stop["tick"]<=start["tick"]:
        raise ValueError("invalid snapshot")
    if start["limit"]!=stop["limit"]:
        return "conflict:limit",None,None
    if any(not set(FIELDS)<=s["count"].keys() for s in (start,stop)):
        return "unproven:counter",None,None
    a,b=([x["count"][k] for k in FIELDS] for x in (start,stop))
    if any(type(v) is not int or v<0 for v in a+b):
        raise ValueError("invalid counter")
    delta=tuple(y-x for x,y in zip(a,b))
    if min(delta)<0:
        return "conflict:reset",None,None
    relation="above" if stop["usage"]>stop["limit"] else "at" if stop["usage"]==stop["limit"] else "below"
    label=next((name for n,name in zip(delta[::-1],("kill","oom","max","high")) if n), "no_counter_change")
    return label,relation,delta

if __name__=="__main__":
    d=load()
    for name,patch in d["cases"].items():
        print(name,*compare(d["identity"], d["before"], dict(d["before"],**patch)))
    print("real_resource_measurement=NOT_RUN")
