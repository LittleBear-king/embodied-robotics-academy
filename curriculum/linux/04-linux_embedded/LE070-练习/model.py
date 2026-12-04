from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import random

ROLES=("map","zero")

def digest(v):
    return sha256(v.encode("utf-8")).hexdigest()

def bundles(f,g):
    data={"map":f"mapping-{g}","zero":f"zero-{g}"}
    return {k:{"v":v,"owner":f["owner"],"gen":g} for k,v in data.items()}

def manifest(f,g):
    d=bundles(f,g)
    return {"owner":f["owner"],"gen":g,"hashes":{k:digest(d[k]["v"]) for k in ROLES}}

def base(f):
    o=f["old"]
    return dict(pointer=o,published={o},fallback=True, manifests={o:manifest(f,o)},members={o:bundles(f,o)})

def prefix(f,n):
    s=base(f)
    g=f["new"]
    for event in f["steps"][:n]:
        if event in ROLES:
            s["members"].setdefault(g,{})[event]=bundles(f,g)[event]
        elif event=="manifest":
            s["manifests"][g]=manifest(f,g)
        elif event=="pointer":
            s["pointer"]=g
            s["published"].add(g)
        elif event=="reclaim":
            s["manifests"].pop(f["old"])
            s["members"].pop(f["old"])
        else:
            raise ValueError("unknown event")
    return s

def valid(f,s,g):
    m=s["manifests"].get(g)
    group=s["members"].get(g,{})
    if m is None or m["owner"]!=f["owner"] or m["gen"]!=g or set(m["hashes"])!=set(ROLES):
        return False
    return all(k in group and group[k]["gen"]==g and group[k]["owner"]==f["owner"]
               and isinstance(group[k]["v"],str) and digest(group[k]["v"])==m["hashes"][k] for k in ROLES)

def recover(f,s):
    g=s["pointer"]
    if type(g) is int and g in (f["old"],f["new"]) and g in s["published"] and valid(f,s,g):
        pick, why=g,"active"
    elif s["fallback"] is True and valid(f,s,f["old"]):
        pick, why=f["old"],"protected"
    else:
        return dict(chosen=None,reason="isolated",payload={})
    return dict(chosen=pick,reason=why,payload={k:s["members"][pick][k]["v"] for k in ROLES})

def modify(f,s,flaws):
    s=deepcopy(s)
    o,g=f["old"],f["new"]
    for event in flaws:
        if event=="drop-new-zero":
            s["members"].get(g,{}).pop("zero",None)
        elif event=="bad-hash":
            if "map" in s["members"].get(g,{}):
                s["members"][g]["map"]["v"]="bad"
        elif event=="wrong-owner":
            if g in s["manifests"]:
                s["manifests"][g]["owner"]="other"
        elif event=="pointer-lost":
            s["pointer"]=None
        elif event=="no-old":
            s["manifests"].pop(o,None)
        elif event=="fallback-denied":
            s["fallback"]=False
        elif event=="premature-pointer":
            s["pointer"]=g
        else:
            raise ValueError("unknown flaw")
    return s

def settings():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def sampled(f):
    rng=random.Random(f["seed"])
    faults=("drop-new-zero","bad-hash","wrong-owner","pointer-lost","no-old","fallback-denied",
            "premature-pointer")
    for _ in range(f["trials"]):
        n=rng.randrange(6)
        yield n,tuple(k for k in faults if rng.randrange(4)==0)

if __name__=="__main__":
    f=settings()
    cases=[recover(f,prefix(f,n))["chosen"] for n in range(6)]
    samples=[recover(f,modify(f,prefix(f,n),faults))["chosen"] for n,faults in sampled(f)]
    print(json.dumps({"prefix":cases,"random":{"old":samples.count(4),"new":samples.count(5),
                                               "isolated":samples.count(None)}},sort_keys=True))
