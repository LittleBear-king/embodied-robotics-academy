"""Synthetic telemetry state machine. Does not interact with devices."""
from pathlib import Path
import json
FIXTURE = Path(__file__).with_name("cases.json")
MAX_AGE = 4

def age_class(now,lo,hi):
    if hi<lo or hi>now:
        return "bad_time"
    if now-lo<=MAX_AGE:
        return "fresh"
    if now-hi>MAX_AGE:
        return "old"
    return "uncertain"

class Monitor:
    def __init__(self):
        self.state="offline"
        self.era=None
        self.used=set()
        self.seq=None
        self.sample=None
        self.count=0
        self.now=None
    def ingest(self,event):
        now,kind,*args=event
        if self.now is not None and now<self.now:
            return self.current("time_regression")
        self.now=now
        if self.state in ("normal","recovering") and self.sample is not None:
            if now-self.sample[0]>MAX_AGE:
                self.state="degraded"
                self.count=0
        if kind=="connect":
            era,=args
            if era in self.used:
                return self.current("reused_era")
            self.era=era
            self.used.add(era)
            self.sample=None
            self.seq=None
            self.count=0
            self.state="recovering"
            return self.current("connect")
        if kind=="disconnect":
            self.state="offline"
            self.era=None
            self.count=0
            return self.current("disconnect")
        if kind=="tick":
            return self.current("tick")
        if kind!="sample":
            return self.current("invalid_event")
        era,seq,lo,hi,clock,mode,value=args
        if self.state=="offline" or era!=self.era:
            return self.current("wrong_era")
        if clock!="T" or mode!="angle":
            return self.current("wrong_schema")
        if self.seq is not None and seq<=self.seq:
            return self.current("not_new")
        quality=age_class(now,lo,hi)
        if quality!="fresh":
            return self.current(quality)
        if self.sample is not None and lo<self.sample[1]:
            return self.current("capture_order_uncertain")
        self.seq=seq
        self.sample=(lo,hi)
        self.count=min(2,self.count+1)
        self.state="normal" if self.count==2 else "recovering"
        return self.current("accepted",(era,seq,value) if self.state=="normal" else None)
    def current(self,reason,publish=None):
        return dict(reason=reason,state=self.state,count=self.count,seq=self.seq,publish=publish)

def report():
    events=json.loads(FIXTURE.read_text())["events"]
    service=Monitor()
    return [service.ingest(event) for event in events]

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
