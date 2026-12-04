"""Paper IRQ, synchronous exception, and worker stages; no live signals."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

def label(x):
    return isinstance(x,str) and bool(x.strip())

class PaperIRQ:
    def __init__(self, capacity):
        if not nat(capacity) or not capacity:
            raise ValueError("capacity")
        self.capacity=capacity
        self.last=0
        self.masked=False
        self.irq_queue=[]
        self.work_queue=[]
        self.external={}
        self.sync={}

    def step(self,t,op,*a):
        if not nat(t) or t<self.last:
            raise ValueError("time")
        if op=="mask":
            flag,=a
            if type(flag) is not bool:
                raise ValueError("mask")
            self.masked=flag
            out="masked" if flag else "unmasked"
        elif op=="irq":
            eid,source=a
            if not label(eid) or not label(source) or eid in self.external:
                raise ValueError("external identity")
            full=len(self.irq_queue)==self.capacity
            self.external[eid]={"source":source,"at":t,"entry":None,"worker":None,
                                "state":"dropped" if full else "pending"}
            if not full:
                self.irq_queue.append(eid)
            out="dropped" if full else "latched"
        elif op=="sync":
            attempt,instruction,kind=a
            if not all(label(x) for x in a) or attempt in self.sync:
                raise ValueError("instruction identity")
            self.sync[attempt]={"instruction":instruction,"kind":kind,"at":t}
            out="sync_entry"
        elif op=="checkpoint":
            if a:
                raise ValueError("checkpoint args")
            if self.masked:
                out="blocked"
            elif not self.irq_queue:
                out="none"
            else:
                eid=self.irq_queue.pop(0)
                e=self.external[eid]
                e.update(entry=t,state="deferred")
                self.work_queue.append(eid)
                out=eid
        elif op=="worker":
            if a:
                raise ValueError("worker args")
            if not self.work_queue:
                out="none"
            else:
                eid=self.work_queue.pop(0)
                self.external[eid].update(worker=t,state="done")
                out=eid
        else:
            raise ValueError("op")
        self.last=t
        return out

    def state(self):
        return {"mask":self.masked,"last":self.last,"irq_queue":list(self.irq_queue),
                "worker_queue":list(self.work_queue),"external":{k:dict(v) for k,v in self.external.items()},
                "sync":{k:dict(v) for k,v in self.sync.items()}}

    def waits(self):
        def elapsed(a,b):
            return None if a is None or b is None else b-a
        return {k:{"arrival_to_entry":elapsed(v["at"],v["entry"]),
                   "entry_to_worker":elapsed(v["entry"],v["worker"]),
                   "arrival_to_worker":elapsed(v["at"],v["worker"])}
                for k,v in self.external.items()}

def report():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    out={}
    for name,data in cases.items():
        q=PaperIRQ(data["capacity"])
        events=[q.step(*a) for a in data["steps"]]
        out[name]={"returns":events,"state":q.state(),"waits":q.waits()}
    return out

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
