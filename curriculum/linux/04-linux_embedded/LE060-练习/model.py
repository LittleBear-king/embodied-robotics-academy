"""Only builds inert, invented text inside an owned temporary directory."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/"cases.json"
KEYS=("target","version","message","notice")
PIECE="synthetic.json"

def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode("utf-8")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def produce(root,era,data):
    if list(root.iterdir()):
        raise ValueError("workspace not empty")
    if set(data)!=set(KEYS) or not all(isinstance(data[k],str) and data[k] for k in KEYS):
        raise ValueError("invalid source")
    value=canonical({"format":"classroom",**data})
    path=root/PIECE
    with path.open("xb") as f:
        f.write(value)
    return dict(era=era,location=root,clean=True,source=digest(canonical(data)),
                artifact=digest(value),size=len(value))

def readback(root,era):
    raw=(root/PIECE).read_bytes()
    try:
        obj=json.loads(raw)
    except (UnicodeDecodeError,json.JSONDecodeError):
        obj=None
    return dict(era=era,location=root,artifact=digest(raw),fields=obj,raw=raw)

def grade(gates):
    return "reject" if False in gates else "unknown" if None in gates else "pass"

def assess(baseline,runs,reads):
    x,y=runs
    a,b=reads
    expected=digest(canonical(baseline))
    source=all(u["source"]==expected for u in runs)
    clean=all(u["clean"] for u in runs)
    separate=x["era"]!=y["era"] and x["location"]!=y["location"]
    witnessed=[]
    for run,rb in zip(runs,reads):
        if rb is None:
            witnessed.append(None)
        else:
            fields=rb["fields"]
            witnessed.append((run["era"],run["location"],run["artifact"],run["size"])==
                        (rb["era"],rb["location"],rb["artifact"],len(rb["raw"]))
                        and digest(rb["raw"])==rb["artifact"]
                        and fields==({"format":"classroom"} | baseline))
    equal=None if a is None or b is None else a["raw"]==b["raw"]
    facts=dict(source=source,clean=clean,separate=separate,read_a=witnessed[0],
               read_b=witnessed[1],equal=equal)
    return dict(status=grade(list(facts.values())),gates=facts,
                artifact=x["artifact"] if equal else None,real_build="not_tested")

def replay():
    data=json.loads(FIXTURE.read_text())
    with TemporaryDirectory(prefix="le060-",dir=HERE) as scratch:
        roots=[Path(scratch)/suffix for suffix in ("alpha","beta")]
        for r in roots:
            r.mkdir()
        runs=[produce(r,n,data) for r,n in zip(roots,("A","B"))]
        reads=[readback(r,n) for r,n in zip(roots,("A","B"))]
        return assess(data,runs,reads)

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True))
