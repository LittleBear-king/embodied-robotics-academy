"""Deterministic synthetic mix freezing with pinned ordered-input hashes."""
from hashlib import sha256
import json

DATA={"A1":("a","站姿"),"A2":("a","重复"),"B1":("b","待机"),
      "B2":("b","测试"),"A3":("a","角度"),"C1":("c","未审")}
EXCLUDE={"A2":"duplicate","C1":"unreviewed"}

def serial(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
def digest(x):return sha256(serial(x)).hexdigest()

def freeze(data,exclude,quotas,capacity,seed):
    if capacity<1 or any(n<0 for n in quotas.values()) or exclude.keys()-data.keys():raise ValueError("mix recipe")
    if any(not reason for reason in exclude.values()):raise ValueError("missing reason")
    selected=[]; discarded=dict(exclude)
    for group,quota in sorted(quotas.items()):
        ids=[i for i,(g,_) in data.items() if g==group and i not in exclude]
        ids.sort(key=lambda i:(digest([seed,i]),i))
        if quota>len(ids):raise ValueError("cannot substitute for missing eligible items")
        selected+=ids[:quota]; discarded.update({i:"quota" for i in ids[quota:]})
    for i,(g,_) in data.items():
        if g not in quotas and i not in discarded:discarded[i]="group-not-in-recipe"
    selected.sort(key=lambda i:(digest([seed,"order",i]),i))
    shards=[selected[i:i+capacity] for i in range(0,len(selected),capacity)]
    body=dict(recipe=dict(version="toy-v1",seed=seed,quotas=quotas,capacity=capacity),
              ordered_ids=selected,excluded=discarded,input_hashes={k:digest(v) for k,v in sorted(data.items())},
              shard_ids=shards,shard_hashes=[digest([(i,*data[i]) for i in s]) for s in shards])
    return dict(**body,manifest_hash=digest(body))

def replay(expected,data,exclude):
    r=expected["recipe"]
    actual=freeze(data,exclude,r["quotas"],r["capacity"],r["seed"])
    return actual==expected

if __name__=="__main__":
    manifest=freeze(DATA,EXCLUDE,{"a":2,"b":1},2,"paper")
    print(json.dumps(dict(manifest=manifest,replay=replay(manifest,DATA,EXCLUDE)),ensure_ascii=False,indent=2))
