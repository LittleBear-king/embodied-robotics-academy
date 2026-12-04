"""Paper writeback accounting. No live device or parameter changes."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

class PaperWriteback:
    def __init__(self, background, pressure):
        if not (nat(background) and nat(pressure) and 0 < background < pressure):
            raise ValueError("thresholds")
        self.background=background
        self.pressure=pressure
        self.pending={}
        self.flight={}
        self.latest={}
        self.generated=0
        self.completed=0
        self.superseded=0
        self.failed_receipts=0

    def state(self):
        p,f=len(self.pending),len(self.flight)
        return {"pending":dict(self.pending),"in_flight":dict(self.flight),"latest":dict(self.latest),
                "pending_count":p,"in_flight_count":f,"unretired":p+f,
                "background_signal":p>=self.background,
                "writer_pressure":p+f>=self.pressure,
                "generated":self.generated,"completed":self.completed,"superseded":self.superseded,
                "failed_receipts":self.failed_receipts,
                "conserved":self.generated==self.completed+self.superseded+p+f}

    def step(self, kind, key, rev=None, ok=None):
        if not isinstance(key,str) or not key:
            raise ValueError("key")
        if kind=="dirty":
            if rev is not None or ok is not None:
                raise ValueError("dirty")
            old=self.latest.get(key,0)
            self.generated+=1
            self.superseded+=key in self.pending
            self.latest[key]=old+1
            self.pending[key]=old+1
            return old+1
        if kind=="submit":
            if rev is not None or ok is not None or key not in self.pending or key in self.flight:
                raise ValueError("submit")
            take=self.pending.pop(key)
            self.flight[key]=take
            return take
        if kind=="complete":
            if not nat(rev) or type(ok) is not bool or self.flight.get(key)!=rev:
                raise ValueError("receipt")
            del self.flight[key]
            if ok:
                self.completed+=1
            elif key in self.pending:
                self.failed_receipts+=1
                self.superseded+=1
            else:
                self.failed_receipts+=1
                self.pending[key]=rev
            return rev
        raise ValueError("operation")

def replay(case):
    m=PaperWriteback(*case["thresholds"])
    out=[]
    for step in case["steps"]:
        try:
            response={"accepted":m.step(*step)}
        except ValueError as e:
            response={"rejected":str(e)}
        out.append({"operation":step,"response":response,"state":m.state()})
    return out

def report():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    return {k:replay(v) for k,v in cases.items()}

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
