import json
from pathlib import Path

def key(path):
    if path=="/" or not path.startswith("/") or any(
       s in ("",".","..") for s in path[1:].split("/")):
        raise ValueError("PATH")
    return path

def parent(path):
    return path.rsplit("/",1)[0] or "/"

def inside(path,anchor):
    return path==anchor or path.startswith(anchor+"/")

def apply(lower, layer, source):
    hide, opaque, adds=set(),set(),{}
    for op,path,value in layer:
        key(path)
        group={"hide":hide,"opaque":opaque,"dir":adds,"file":adds}.get(op)
        if group is None:
            raise ValueError("ACTION")
        if path in group:
            raise ValueError("DUPLICATE")
        if op in ("dir","file"):
            if (op=="dir" and value is not None) or (op=="file" and not isinstance(value,str)):
                raise ValueError("VALUE")
            adds[path]=(op,value,source)
        else:
            if value is not None:
                raise ValueError("VALUE")
            group.add(path)
    cut=hide | {p for p,t in adds.items() if t[0]=="file"}
    result={p:t for p,t in lower.items()
            if not any(inside(p,c) for c in cut)
            and not any(p.startswith(c+"/") for c in opaque)}
    result.update(adds)
    for p in sorted(result):
        if p!="/" and result.get(parent(p),("missing",))[0]!="dir":
            raise ValueError("PARENT")
    for p in hide:
        if result.get(parent(p),("missing",))[0]!="dir":
            raise ValueError("MARKER_PARENT")
    for p in opaque:
        if result.get(p,("missing",))[0]!="dir":
            raise ValueError("OPAQUE_TARGET")
    return result

def difference(a,b):
    return {p:"ADD" if p not in a else "HIDE" if p not in b else
            "TYPE" if a[p][0]!=b[p][0] else "CHANGE" if a[p][1]!=b[p][1] else "SOURCE"
            for p in sorted(a.keys()|b.keys()) if a.get(p)!=b.get(p)}

def cases():
    d=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    lower=apply({"/":("dir",None,"root")},d["base"],"base")
    for n,delta,want in d["cases"]:
        try:
            out=difference(lower,apply(lower,delta,n))
        except ValueError as e:
            out=str(e)
        yield n,out,want

if __name__=="__main__":
    r=list(cases())
    for n,a,b in r:
        print(n,json.dumps(a,sort_keys=True),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in r))
