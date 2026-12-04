from copy import deepcopy
import hashlib
import json
from pathlib import Path

def sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def diff(a,b):
    return {p:[a.get(p),b.get(p)] for p in sorted(a.keys()|b.keys()) if a.get(p)!=b.get(p)}

def verify(bundle):
    rows=bundle["layers"]
    if not rows or [x["id"] for x in rows]!=bundle["plan"]:
        return "ORDER"
    if len(set(bundle["plan"]))!=len(rows):
        return "DUPLICATE"
    view={}
    reports=[]
    prev="root"
    for row in rows:
        if row["parent"]!=prev:
            return "PARENT"
        if sha(row["ops"])!=row["sha"]:
            return "DIGEST"
        if len({p for _,p,_ in row["ops"]})!=len(row["ops"]):
            return "DUPLICATE"
        new=dict(view)
        for op,p,val in row["ops"]:
            if (not p.startswith("/paper/") or "/" in p[len("/paper/"):]
                or p[len("/paper/"):] in ("",".","..")):
                return "PATH"
            if op=="put" and isinstance(val,str):
                new[p]=[val,row["id"]]
            elif op=="hide" and val is None:
                if p not in view:
                    return "MISSING_TARGET"
                del new[p]
            else:
                return "ACTION"
        reports.append(dict(layer=row["id"],diff=diff(view,new)))
        view=new
        prev=row["id"]
    if view!=bundle["expected"]:
        return "FINAL"
    return {"stages":reports,"final":view}

def cases():
    fixture=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name,path,value,want in fixture["cases"]:
        b=deepcopy(fixture["base"])
        if path:
            item=b
            for key in path[:-1]:
                item=item[key]
            item[path[-1]]=value
        if want=="ACTION_RESEALED":
            b["layers"][1]["sha"]=sha(b["layers"][1]["ops"])
            want="ACTION"
        elif want=="PATH_RESEALED":
            b["layers"][1]["sha"]=sha(b["layers"][1]["ops"])
            want="PATH"
        yield name,verify(b),want

if __name__=="__main__":
    r=list(cases())
    for name,a,b in r:
        print(name,json.dumps(a,sort_keys=True),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in r))
