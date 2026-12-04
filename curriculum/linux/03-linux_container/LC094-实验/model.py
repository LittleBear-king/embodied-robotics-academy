"""Classify a synthetic startup ledger. No processes or clocks are controlled."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def evaluate(d, rows, cutoff):
    if type(cutoff) is not int or cutoff < 0:
        raise ValueError("bad cutoff")
    order=d["stages"]
    used={}
    for identity, stage, tick in rows:
        if identity!=d["identity"]:
            continue
        if stage not in order or type(tick) is not int or tick<0:
            raise ValueError("bad row")
        if tick>=cutoff:
            continue
        if stage in used:
            return "conflict",None
        used[stage]=tick
    times=[used[s] for s in order if s in used]
    if any(a>=b for a,b in zip(times,times[1:])):
        return "conflict",None
    for s in order:
        if s not in used:
            return "unknown:"+s,None
    span=times[-1]-times[0]
    return ("on_time" if span<=d["budget"] else "late"),span

if __name__=="__main__":
    d=load()
    for end in (4,8,10,11):
        print(end,*evaluate(d,d["events"],end))
    print("real_service_measurement=NOT_RUN")
