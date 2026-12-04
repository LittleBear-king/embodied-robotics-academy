"""Paper threaded IRQ admission and batch wake intent; no actual scheduling."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

def text(x):
    return isinstance(x,str) and bool(x.strip())

class PaperThread:
    def __init__(self):
        self.last=0
        self.pending=[]
        self.active=None
        self.next_run=1
        self.entries={}
        self.done={}
        self.wakes=0
        self.coalesced=0

    def step(self,t,op,*args):
        if not nat(t) or t<self.last:
            raise ValueError("time")
        if op=="primary":
            event,kind=args
            if not text(event) or event in self.entries or kind not in ("unowned","unknown","handled","wake"):
                raise ValueError("primary")
            self.entries[event]={"time":t,"kind":kind}
            if kind=="wake":
                preexisting=bool(self.pending)
                self.pending.append(event)
                if preexisting:
                    self.coalesced+=1
                    ret="coalesced_intent"
                else:
                    self.wakes+=1
                    ret="new_intent"
            else:
                ret=kind
        elif op=="start":
            if args or self.active is not None or not self.pending:
                raise ValueError("start")
            n=self.next_run
            self.next_run+=1
            self.active={"run":n,"begin":t,"items":self.pending[:]}
            self.pending.clear()
            ret=n
        elif op in ("done","finish"):
            if not args or not nat(args[0]) or self.active is None or self.active["run"]!=args[0]:
                raise ValueError("run identity")
            run,*rest=args
            if op=="finish":
                if rest or any(x not in self.done for x in self.active["items"]):
                    raise ValueError("unfinished items")
                self.active=None
                ret="thread_finished"
            else:
                event,=rest
                if not text(event) or event not in self.active["items"] or event in self.done:
                    raise ValueError("work identity")
                self.done[event]={"run":run,"done_at":t,
                                  "start_delay":self.active["begin"]-self.entries[event]["time"],
                                  "work_span":t-self.active["begin"]}
                ret=event
        else:
            raise ValueError("operation")
        self.last=t
        return ret

    def state(self):
        return {"last":self.last,"pending":list(self.pending),
                "active":None if self.active is None else dict(self.active,items=self.active["items"][:]),
                "entries":{k:dict(v) for k,v in self.entries.items()},
                "done":{k:dict(v) for k,v in self.done.items()},"wakes":self.wakes,
                "coalesced":self.coalesced,"next_run":self.next_run}

def replay(steps):
    m=PaperThread()
    all_rows=[]
    for s in steps:
        try:
            r={"ok":m.step(*s)}
        except ValueError as e:
            r={"rejected":str(e)}
        all_rows.append({"action":s,"result":r,"state":m.state()})
    return all_rows

def report():
    spec=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    return {k:replay(v) for k,v in spec.items()}

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
