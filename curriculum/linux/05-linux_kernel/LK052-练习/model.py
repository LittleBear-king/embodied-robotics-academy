"""Paper handler lifecycle only; never registers or changes a real IRQ."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

def label(x):
    return isinstance(x,str) and bool(x.strip())

class PaperLine:
    def __init__(self):
        self.gen={}
        self.owners={}
        self.latest=0

    def step(self,t,op,owner,*a):
        if not nat(t) or t<self.latest or not label(owner):
            raise ValueError("time or owner")
        if op=="register":
            if a or owner in self.owners:
                raise ValueError("register")
            g=self.gen.get(owner,0)+1
            self.gen[owner]=g
            self.owners[owner]={"gen":g,"route":"ready","events":{}}
            outcome=g
        else:
            if owner not in self.owners or not a or not nat(a[0]) or self.owners[owner]["gen"]!=a[0]:
                raise ValueError("generation")
            g,*rest=a
            x=self.owners[owner]
            ev=x["events"]
            if op in ("open","close","release"):
                if rest:
                    raise ValueError("arity")
                if op=="open":
                    if x["route"]!="ready":
                        raise ValueError("open")
                    x["route"]="open"
                elif op=="close":
                    if x["route"]!="open":
                        raise ValueError("close")
                    x["route"]="closing"
                else:
                    if x["route"]!="closing" or any(v["state"]!="retired" for v in ev.values()):
                        raise ValueError("undrained")
                    del self.owners[owner]
                outcome=op
            else:
                event,*tail=rest
                if not label(event):
                    raise ValueError("event")
                if op=="arrive":
                    if tail or x["route"]!="open" or event in ev:
                        raise ValueError("admission")
                    ev[event]={"state":"pending","at":t,"history":[["arrive",t]]}
                    outcome="pending"
                else:
                    if event not in ev:
                        raise ValueError("identity")
                    expected={"enter":"pending","ack":"handler","finish":"acknowledged",
                              "worker_start":"queued","worker_finish":"running"}
                    if op not in expected or ev[event]["state"]!=expected[op]:
                        raise ValueError("phase")
                    if op=="finish":
                        if len(tail)!=1 or type(tail[0]) is not bool:
                            raise ValueError("defer")
                        outcome="queued" if tail[0] else "retired"
                    elif tail:
                        raise ValueError("arity")
                    else:
                        outcome={"enter":"handler","ack":"acknowledged",
                                 "worker_start":"running","worker_finish":"retired"}[op]
                    ev[event]["state"]=outcome
                    ev[event]["history"].append([op,t])
        self.latest=t
        return outcome

    def state(self):
        owners={}
        for name,o in sorted(self.owners.items()):
            owners[name]={"gen":o["gen"],"route":o["route"],
                          "events":{k:{"state":v["state"],"at":v["at"],
                                       "history":[list(h) for h in v["history"]]}
                                    for k,v in o["events"].items()}}
        return {"latest":self.latest,"generations":dict(self.gen),"owners":owners}

def replay(steps):
    x=PaperLine()
    rows=[]
    for row in steps:
        try:
            result={"ok":x.step(*row)}
        except ValueError as e:
            result={"rejected":str(e)}
        rows.append({"action":row,"result":result,"state":x.state()})
    return rows

def report():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    return {k:replay(v) for k,v in cases.items()}

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
