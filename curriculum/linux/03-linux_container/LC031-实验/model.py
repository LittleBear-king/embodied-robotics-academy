import json
from pathlib import Path

def ancestors(path):
    parts=path.split("/")[1:]
    return ["/"]+["/"+"/".join(parts[:i]) for i in range(1,len(parts))]

def validate(path):
    if path!="/" and (not path.startswith("/") or any(p in ("",".","..") for p in path.split("/")[1:])):
        raise ValueError("PATH")

def apply(tree, rows, layer):
    new=tree.copy()
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("DUPLICATE")
    for path,kind,value in rows:
        validate(path)
        if path=="/" or kind not in {"dir","file","link","remove"}:
            raise ValueError("KIND")
        if any(new.get(p,("missing",))[0]!="dir" for p in ancestors(path)):
            raise ValueError("PARENT")
        old=new.get(path)
        if kind=="remove" and old is None:
            raise ValueError("MISSING")
        if kind=="remove" or old and old[0]!=kind:
            for child in tuple(new):
                if child==path or child.startswith(path+"/"):
                    del new[child]
        if kind!="remove":
            new[path]=(kind,value,layer)
    return new

def report(before,after):
    out={}
    for path in sorted(before.keys() | after.keys()):
        a,b=before.get(path),after.get(path)
        if a==b:
            continue
        out[path]="ADD" if a is None else "REMOVE" if b is None else (
            "TYPE" if a[0]!=b[0] else "VALUE" if a[1]!=b[1] else "PROVENANCE")
    return out

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    base=apply({"/":("dir",None,"paper-root")},data["base"],"base")
    for label,rows,expected in data["cases"]:
        try:
            after=apply(base,rows,label)
            actual=report(base,after)
        except ValueError as exc:
            actual=str(exc)
        yield label,actual,expected

if __name__=="__main__":
    rows=list(cases())
    for name,actual,want in rows:
        print(name,json.dumps(actual,sort_keys=True),"PASS" if actual==want else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
