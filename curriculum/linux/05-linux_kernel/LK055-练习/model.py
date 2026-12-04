"""Synthetic per-CPU pending types, payload obligations and service budgets."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

VECTORS=("rx","tick")

class PaperSoft:
    def __init__(self, policy):
        if policy not in ("first","round"):
            raise ValueError("policy")
        self.policy=policy
        self.last=0
        self.queue={c:{v:[] for v in VECTORS} for c in ("P","Q")}
        self.cursor={c:0 for c in self.queue}
        self.arrivals={}
        self.served={}
        self.new_marks=0
        self.covered_marks=0

    def raise_one(self,t,cpu,vector,eid):
        if (not nat(t) or t<self.last or cpu not in self.queue or vector not in VECTORS
                or not isinstance(eid,str) or not eid or eid in self.arrivals):
            raise ValueError("raise")
        key=self.queue[cpu][vector]
        covered=bool(key)
        key.append(eid)
        self.arrivals[eid]={"cpu":cpu,"vector":vector,"at":t}
        self.covered_marks+=covered
        self.new_marks+=not covered
        self.last=t
        return "existing_mark" if covered else "new_mark"

    def service(self,t,cpu,budget,context):
        if (not nat(t) or t<self.last or cpu not in self.queue or not nat(budget)
                or context not in ("exit","worker")):
            raise ValueError("service window")
        q=self.queue[cpu]
        emitted=[]
        for i in range(budget):
            start=self.cursor[cpu] if self.policy=="round" else 0
            chosen=next((j for k in range(len(VECTORS)) for j in [(start+k)%len(VECTORS)]
                         if q[VECTORS[j]]),None)
            if chosen is None:
                break
            v=VECTORS[chosen]
            eid=q[v].pop(0)
            if self.policy=="round":
                self.cursor[cpu]=(chosen+1)%len(VECTORS)
            self.served[eid]={"cpu":cpu,"vector":v,"at":t,"window":context,
                              "wait":t-self.arrivals[eid]["at"]}
            emitted.append(eid)
        self.last=t
        return {"served":emitted,"unused":budget-len(emitted),
                "remaining":sum(map(len,q.values())), "marked_types":[v for v in VECTORS if q[v]]}

    def state(self):
        queue={c:{v:list(ids) for v,ids in q.items()} for c,q in self.queue.items()}
        return {"queue":queue,"cursor":dict(self.cursor),"marks":{c:[v for v,ids in q.items() if ids] for c,q in queue.items()},
                "arrivals":{k:dict(v) for k,v in self.arrivals.items()},
                "served":{k:dict(v) for k,v in self.served.items()},
                "new_marks":self.new_marks,"covered_marks":self.covered_marks,"last":self.last}

def report():
    spec=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    out={}
    for name,case in spec.items():
        p=PaperSoft(case["policy"])
        rows=[]
        for op,*args in case["steps"]:
            result=getattr(p,{"raise":"raise_one","window":"service"}[op])(*args)
            rows.append({"event":[op,*args],"result":result,"state":p.state()})
        out[name]=rows
    return out

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
