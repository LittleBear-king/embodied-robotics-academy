from copy import deepcopy
import hashlib
import json
from pathlib import Path

def digest(raw):
    return "sha256:"+hashlib.sha256(raw.encode("utf8")).hexdigest()

def encode(item):
    return json.dumps(item,sort_keys=True,separators=(",",":"))

def create(data):
    store,aliases={},{}
    def put(kind,raw):
        h=digest(raw)
        store[h]=raw
        return [kind,h,len(raw.encode("utf8"))]
    layers={k:put("layer",encode(v)) for k,v in data["layers"].items()}
    configs={k:put("config",encode(v)) for k,v in data["configs"].items()}
    for label,config,names in data["manifests"]:
        aliases[label]=put("manifest",encode({"config":configs[config],
                                               "layers":[layers[n] for n in names]}))
    return store,aliases,layers

def replay(store,descriptor):
    def get(desc,kind):
        actual,h,size=desc
        if actual!=kind:
            raise ValueError("TYPE")
        if h not in store:
            raise ValueError("MISSING")
        raw=store[h]
        if len(raw.encode("utf8"))!=size:
            raise ValueError("SIZE")
        if digest(raw)!=h:
            raise ValueError("DIGEST")
        return json.loads(raw)
    manifest=get(descriptor,"manifest")
    get(manifest["config"],"config")
    view={}
    for d in manifest["layers"]:
        view.update(get(d,"layer"))
    return view

def cases():
    d=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name,start,end,edit,want in d["cases"]:
        store,aliases,layers=create(d)
        tag="paper:preview"
        tags={tag:aliases[start]}
        first=deepcopy(tags[tag])
        tags[tag]=aliases[end]
        last=deepcopy(tags[tag])
        x=replay(store,first)
        if edit=="drop":
            del store[layers["mid"][1]]
        elif edit=="same-size":
            store[layers["mid"][1]]=store[layers["mid"][1]].replace("blue","pink")
        elif edit=="size":
            last[2]+=1
        elif edit=="type":
            last[0]="config"
        try:
            y=replay(store,last)
            got=[first[1]==last[1],{k:[x.get(k),y.get(k)] for k in sorted(x.keys()|y.keys())
                                   if x.get(k)!=y.get(k)}]
        except ValueError as e:
            got=str(e)
        yield name,got,want

if __name__=="__main__":
    r=list(cases())
    for n,a,b in r:
        print(n,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in r))
