"""Synthetic request queue, no storage or kernel interaction."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

class PaperQueue:
    def __init__(self, depth, limit):
        if not (nat(depth) and depth and nat(limit) and limit):
            raise ValueError("limits")
        self.depth=depth
        self.limit=limit
        self.last=0
        self.wait=[]
        self.flight={}
        self.ticket={}
        self.pieces={}
        self.delivered={}

    def state(self):
        return {"last":self.last,"wait":[list(x) for x in self.wait],
                "flight":{k:{"ticket":t,"ids":list(ids),"issue":i,"served":s}
                          for k,(t,ids,i,s) in self.flight.items()},
                "pieces":{k:list(v) for k,v in self.pieces.items()},
                "delivered":{k:dict(v) for k,v in self.delivered.items()},
                "ticket":dict(self.ticket)}

    def step(self,t,op,*a):
        if not nat(t) or t<self.last:
            raise ValueError("time")
        if op=="arrive":
            key,direction,start,n=a
            if (not isinstance(key,str) or not key or key in self.pieces or direction not in ("R","W")
                    or not nat(start) or not nat(n) or not 0<n<=self.limit):
                raise ValueError("piece")
            tail=self.wait[-1] if self.wait else []
            if tail:
                d,left,length,_=self.pieces[tail[-1]]
                compatible=(d==direction and left+length==start
                            and sum(self.pieces[x][2] for x in tail)+n<=self.limit)
            else:
                compatible=False
            self.pieces[key]=(direction,start,n,t)
            if compatible:
                tail.append(key)
            else:
                self.wait.append([key])
            out={"merged":compatible}
        elif op=="issue":
            if a or not self.wait or len(self.flight)==self.depth:
                raise ValueError("issue")
            tag=next(k for k in range(self.depth) if k not in self.flight)
            gen=self.ticket.get(tag,0)+1
            self.ticket[tag]=gen
            ids=self.wait.pop(0)
            self.flight[tag]=(gen,ids,t,0)
            out={"tag":tag,"ticket":gen,"pieces":list(ids)}
        elif op in ("progress","fail"):
            key,gen,*rest=a
            if not (nat(key) and nat(gen)) or key not in self.flight or self.flight[key][0]!=gen:
                raise ValueError("receipt identity")
            g,ids,begin,served=self.flight[key]
            total=sum(self.pieces[p][2] for p in ids)
            if op=="progress":
                n,=rest
                if not nat(n) or not 0<n<=total-served:
                    raise ValueError("progress")
                served+=n
            elif rest:
                raise ValueError("arity")
            done=[]
            prefix=0
            for p in ids:
                _,_,n,arrived=self.pieces[p]
                if p not in self.delivered and (prefix+n<=served or op=="fail"):
                    self.delivered[p]={"state":"ok" if prefix+n<=served else "error",
                                       "served":max(0,min(n,served-prefix)),
                                       "at":t,"wait":begin-arrived,"device_span":t-begin}
                    done.append(p)
                prefix+=n
            if served==total or op=="fail":
                del self.flight[key]
            else:
                self.flight[key]=(g,ids,begin,served)
            out={"retired":done}
        else:
            raise ValueError("operation")
        self.last=t
        return out

def replay(case):
    x=PaperQueue(case["depth"],case["limit"])
    rows=[]
    for op in case["steps"]:
        try:
            r={"ok":x.step(*op)}
        except ValueError as e:
            r={"rejected":str(e)}
        rows.append({"operation":op,"response":r,"state":x.state()})
    return rows

def report():
    return {k:replay(c) for k,c in json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8")).items()}

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
