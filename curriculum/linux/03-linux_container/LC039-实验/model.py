import hashlib
import json
from pathlib import Path

STEPS=(
    ("base",(),("base",),"/paper/base"),
    ("tool",("base",),("lock",),"/paper/tool"),
    ("compile",("tool",),("source","recipe"),"/paper/app"),
    ("note",("base",),("note",),"/paper/note"),
    ("pack",("compile","note"),(),"/paper/stamp")
)

def sig(x):
    raw=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(raw).hexdigest()

def build(d,cache):
    keys,tree,states={}, {}, {}
    for name,parents,fields,path in STEPS:
        inputs=[d[f] for f in fields]
        k=sig([name,[keys[p] for p in parents],inputs])
        keys[name]=k
        states[name]="HIT" if k in cache else "MISS"
        if name=="compile":
            value=d["source"]
        elif name=="pack":
            value="assembled"
        else:
            value=inputs[0]
        if k not in cache:
            cache[k]=value
        tree[path]=cache[k]
    return states,tree,keys

def verdict(baseline,patch,evict):
    cache={}
    _,before,first=build(baseline,cache)
    for step in evict:
        del cache[first[step]]
    changed={**baseline,**patch}
    states,after,last=build(changed,cache)
    causes={}
    for name,parents,fields,_ in STEPS:
        direct=[f for f in fields if baseline[f]!=changed[f]]
        upstream=[p for p in parents if first[p]!=last[p]]
        if direct or upstream:
            causes[name]=direct+["parent:"+p for p in upstream]
        elif states[name]=="MISS":
            causes[name]=["absent"]
    return {"miss":[n for n,v in states.items() if v=="MISS"],
            "causes":causes,
            "visible":{p:[before[p],after[p]] for p in sorted(before) if before[p]!=after[p]}}

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name,patch,evict,want in data["cases"]:
        yield name,verdict(data["base"],patch,evict),want

if __name__=="__main__":
    r=list(cases())
    for n,a,b in r:
        print(n,json.dumps(a,sort_keys=True),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in r))
