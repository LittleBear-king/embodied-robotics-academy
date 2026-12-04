"""Synthetic range coverage with unit pages and deterministic eviction."""
from collections import OrderedDict
from pathlib import Path
import json

def nat(x):
    return type(x) is int and x >= 0

class PaperCache:
    def __init__(self, width, capacity, volumes):
        if not (nat(width) and width and nat(capacity) and capacity):
            raise ValueError("geometry")
        self.width=width
        self.capacity=capacity
        self.volumes=volumes
        self.cache=OrderedDict()

    def _size(self,obj,epoch):
        key=(obj,epoch)
        if key not in self.volumes:
            raise ValueError("identity")
        return self.volumes[key]

    def _keep(self,key,state):
        self.cache[key]=state
        self.cache.move_to_end(key)
        if len(self.cache)>self.capacity:
            self.cache.popitem(last=False)

    def prefetch(self,obj,epoch,page,ready):
        size=self._size(obj,epoch)
        if not nat(page) or page*self.width>=size or type(ready) is not bool:
            raise ValueError("prefetch")
        key=(obj,epoch,page)
        old=self.cache.get(key)
        self._keep(key,"prefetch_ready" if ready or old=="prefetch_ready" else
                   old if old=="demand_ready" else "pending")

    def read(self,obj,epoch,start,length):
        size=self._size(obj,epoch)
        if not (nat(start) and nat(length)):
            raise ValueError("range")
        end=min(start+length,size)
        pieces=[]
        for p in range(start//self.width,(end-1)//self.width+1) if end>start else ():
            lo=max(start,p*self.width)
            hi=min(end,(p+1)*self.width)
            key=(obj,epoch,p)
            prev=self.cache.get(key)
            via="ready_hit" if prev in ("prefetch_ready","demand_ready") else (
                "pending_miss" if prev=="pending" else "absent_miss")
            pieces.append({"page":p,"bytes":hi-lo,"kind":via,"previous":prev})
            self._keep(key,prev if via=="ready_hit" else "demand_ready")
        bytes_hit=sum(x["bytes"] for x in pieces if x["kind"]=="ready_hit")
        done=max(0,end-start)
        status=("empty" if done==0 else "full_hit" if done==bytes_hit
                else "full_miss" if bytes_hit==0 else "mixed")
        return {"status":status,"demand_bytes":done,"hit_bytes":bytes_hit,
                "slices":pieces,"demand_loads":sum(x["kind"]!="ready_hit" for x in pieces)}

    def snapshot(self):
        return [[*k,v] for k,v in self.cache.items()]

def report():
    spec=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    sizes={(obj,epoch):length for obj,epoch,length in spec["sizes"]}
    got={}
    for name,case in spec["cases"].items():
        model=PaperCache(spec["page_width"],case["capacity"],sizes)
        rows=[]
        for op,*args in case["steps"]:
            if op=="prefetch":
                model.prefetch(*args)
            elif op=="read":
                rows.append(model.read(*args))
            else:
                raise ValueError("operation")
        got[name]={"reads":rows,"final_lru":model.snapshot()}
    return got

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
