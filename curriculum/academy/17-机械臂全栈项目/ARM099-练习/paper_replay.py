"""Pure, synthetic point-error aggregation."""
import json

def replay(raw, spec):
    if set(raw)!={"id","trials"} or raw["id"]!="paper-run-r17":
        raise ValueError("unsupported dataset")
    if set(spec)!={"version","unit","threshold"} or spec["version"]!="paper-spec-1" or spec["unit"]!="paper-mm":
        raise ValueError("unsupported specification")
    limit=spec["threshold"]
    if type(limit) is not int or limit<0:
        raise ValueError("invalid threshold")
    seen=set()
    rows=[]
    for record in raw["trials"]:
        if set(record)!={"name","observed","target"}:
            raise ValueError("bad row")
        name,x,y=record["name"],record["observed"],record["target"]
        if name not in {"a","b","c"} or name in seen or type(y) is not int or (x is not None and type(x) is not int):
            raise ValueError("bad row identity or value")
        seen.add(name)
        error=None if x is None else abs(x-y)
        state="unknown" if error is None else ("pass" if error<=limit else "fail")
        rows.append([name,state,error])
    if seen!={"a","b","c"}:
        raise ValueError("incomplete paper design")
    rows.sort()
    out={k:sum(row[1]==label for row in rows)
         for k,label in (("passed","pass"),("fail","fail"),("unknown","unknown"))}
    out["rows"]=rows
    out["max_abs"]=max((r[2] for r in rows if r[2] is not None),default=None)
    return (json.dumps(out,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
