"""Versioned JSONL for fictional offline greenhouse observations."""
import json
from pathlib import Path
from math import isfinite

def pairs(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("repeated JSON member: "+k)
        d[k]=v
    return d
def no_constant(s): raise ValueError("invalid JSON constant: "+s)
def require(d, names):
    if type(d) is not dict or d.keys()!=set(names): raise ValueError("fields do not match schema")
def nonempty(x): return type(x) is str and bool(x.strip())
def decode(text):
    lines=text.splitlines()
    if not lines: raise ValueError("no header")
    result=[]
    seen=set()
    for n,line in enumerate(lines,1):
        try:
            d=json.loads(line,object_pairs_hook=pairs,parse_constant=no_constant)
            if n==1:
                require(d,("type","version","scenario","length_unit","time_unit","temperature_unit"))
                if (d["type"]!="header" or type(d["version"]) is not int or d["version"] not in (1,2) or
                    not nonempty(d["scenario"]) or (d["length_unit"],d["time_unit"],d["temperature_unit"])!=("mm","ms","degC")):
                    raise ValueError("unsupported header")
                version=d["version"]
                continue
            optional=("quality",) if version==2 else ()
            require(d,("type","event","session","sample_ms","receive_ms","x_mm","y_mm","z_mm","temp_c")+optional)
            if d["type"]!="sample" or not nonempty(d["event"]) or not nonempty(d["session"]):
                raise ValueError("bad identity")
            if d["event"] in seen: raise ValueError("duplicate event")
            for k in ("sample_ms","receive_ms","x_mm","y_mm","z_mm"):
                if type(d[k]) is not int or d[k]<0: raise ValueError("bad integer "+k)
            q=d["temp_c"]
            if q is not None and not (type(q) is int or type(q) is float and isfinite(q)): raise ValueError("bad temperature")
            if version==2 and d["quality"]!=("missing" if q is None else "observed"): raise ValueError("quality contradicts temperature")
            d.setdefault("quality","unclassified_v1")
            seen.add(d["event"])
            result.append(d)
        except ValueError as exc:
            raise ValueError(f"line {n}: {exc}") from exc
    return version,result
def main():
    for name in ("sample-v1.jsonl","sample-v2.jsonl"):
        version,rows=decode(Path(__file__).with_name(name).read_text(encoding="utf-8"))
        print(json.dumps(dict(version=version,events=[r["event"] for r in rows],quality=[r["quality"] for r in rows])))
if __name__=="__main__": main()
