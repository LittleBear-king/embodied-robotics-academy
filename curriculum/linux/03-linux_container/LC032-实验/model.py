import json
from pathlib import Path

def pieces(path):
    if path=="/":
        return []
    if not path.startswith("/") or any(x in ("",".","..") for x in path.split("/")[1:]):
        raise ValueError("PATH")
    return path.split("/")[1:]

def build(raw):
    layers={}
    for name,rows in raw.items():
        tree={"/":("dir",None)}
        for path,kind,value in rows:
            parts=pieces(path)
            parent="/"+"/".join(parts[:-1])
            if path in tree or kind not in ("dir","file","link"):
                raise ValueError("LAYER")
            if tree.get(parent,("missing",))[0]!="dir":
                raise ValueError("PARENT")
            tree[path]=(kind,value)
        layers[name]=tree
    return layers

def lookup(layers,order,path):
    if not order or len(set(order))!=len(order) or any(x not in layers for x in order):
        raise ValueError("ORDER")
    active=list(order)
    prefix=""
    kind,value="dir",None
    for part in pieces(path):
        if kind!="dir":
            return ["BLOCKED",prefix,active[0]]
        prefix+="/"+part
        hits=[(name,layers[name][prefix]) for name in active if prefix in layers[name]]
        if not hits:
            return ["ABSENT",prefix,None]
        kind,value=hits[0][1]
        if kind=="dir":
            active=[]
            for name,(k,_) in hits:
                if k!="dir":
                    break
                active.append(name)
        else:
            active=[hits[0][0]]
    return [kind,value,active]

def label(a,b):
    va,vb=a[0] not in ("ABSENT","BLOCKED"),b[0] not in ("ABSENT","BLOCKED")
    if not va and not vb:
        return "INVISIBLE_SAME" if a==b else "INVISIBLE_REASON"
    if va!=vb:
        return "ADD" if vb else "HIDE"
    if a[0]!=b[0]:
        return "TYPE"
    if a[1]!=b[1]:
        return "VALUE"
    return "SAME" if a[2]==b[2] else "SOURCE"

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    layers=build(data["layers"])
    for name,path,want in data["queries"]:
        a,b=(lookup(layers,order,path) for order in data["orders"])
        yield name,[a,b,label(a,b)],want

if __name__=="__main__":
    rows=list(cases())
    for case,got,want in rows:
        print(case,json.dumps(got),"PASS" if got==want else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
