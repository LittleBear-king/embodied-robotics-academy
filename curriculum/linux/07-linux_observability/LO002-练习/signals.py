"""Synthetic, in-memory dual-baseline evidence; never observes a process."""
import itertools
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction
from collections import Counter

START, END = 40, 56
CONTEXT = ("paper-controller","gen-3","virtual-monotonic","uniform-fixture-v1")
CHANNELS = ("metrics","logs","traces","profiles")
TARGET = (41,44,47,50,53)

@dataclass(frozen=True)
class Entry:
    channel: str
    tick: int
    context: tuple
    token: str
    payload: tuple

@dataclass(frozen=True)
class Capture:
    scope: tuple
    mode: str
    expected_work: int
    enabled: tuple
    metric_left: int | None
    metric_right: int | None
    metric_epoch: tuple
    log_loss: int | None
    records: tuple

class Rejected(ValueError):
    pass

def need(ok,why):
    if not ok:
        raise Rejected(why)

def entry(ch,t,token,*payload):
    return Entry(ch,t,CONTEXT,token,payload)

RECORDS = (
    entry("logs",43,"log-A","A","done"),
    entry("logs",52,"log-B","B","done"),
    entry("logs",56,"log-boundary","other","done"),
    entry("traces",42,"span-A","A",43),
    entry("traces",45,"span-B","B",52),
    entry("traces",50,"span-C","C",57),
    entry("profiles",41,"p41","idle"),
    entry("profiles",44,"p44","idle"),
    entry("profiles",47,"p47","decode"),
    entry("profiles",53,"p53","parse"),
)
ACTIVE=Capture(CONTEXT,"workload-on",3,CHANNELS,20,23,(3,3),1,RECORDS)
IDLE=Capture(CONTEXT,"zero-work-observers-on",0,CHANNELS,20,20,(3,3),0,
             tuple(entry("profiles",t,f"idle-{t}","idle") for t in TARGET))
OFF=Capture(CONTEXT,"workload-on-observers-off",3,(),None,None,(3,3),None,())

def report(c):
    need(c.scope==CONTEXT,"capture-context")
    need(c.mode in ("workload-on","zero-work-observers-on","workload-on-observers-off"),"mode")
    enabled=set(c.enabled)
    need(len(enabled)==len(c.enabled) and enabled<=set(CHANNELS),"enabled-set")
    need(type(c.expected_work) is int and c.expected_work>=0,"workload-count")
    if c.mode=="zero-work-observers-on":
        need(c.expected_work==0 and enabled==set(CHANNELS),"zero-work-context")
    if c.mode=="workload-on-observers-off":
        need(c.expected_work>0 and not enabled,"observers-off-context")
    if c.mode=="workload-on":
        need(c.expected_work>0 and enabled==set(CHANNELS),"workload-enabled-context")
    if "metrics" in enabled:
        need(c.metric_epoch==(3,3),"counter-epoch")
        need(type(c.metric_left) is int and type(c.metric_right) is int and
             0<=c.metric_left<=c.metric_right,"counter-bounds")
        delta=c.metric_right-c.metric_left
    else:
        need((c.metric_left,c.metric_right)==(None,None),"disabled-counter-payload")
        delta=None
    if "logs" in enabled:
        need(type(c.log_loss) is int and c.log_loss>=0,"log-loss")
    else:
        need(c.log_loss is None,"disabled-log-loss")
    logs, spans, crossings, profiles = [], [], [], {}
    seen=set()
    excluded=0
    for e in c.records:
        need(e.context==CONTEXT,"record-context")
        need(e.channel in enabled and e.channel!="metrics","record-channel")
        need(type(e.tick) is int,"timestamp")
        need(e.token and e.token not in seen,"token")
        seen.add(e.token)
        if e.channel=="traces":
            need(len(e.payload)==2 and type(e.payload[1]) is int and e.tick<=e.payload[1],"span")
            name,end=e.payload
            if e.tick<END and end>START and (e.tick<START or end>END):
                crossings.append(name)
                continue
            if not (START<=e.tick<END and end<=END and end>e.tick):
                excluded+=1
                continue
            spans.append((name,end-e.tick))
        elif not START<=e.tick<END:
            excluded+=1
        elif e.channel=="logs":
            need(len(e.payload)==2 and e.payload[1]=="done","log-format")
            logs.append((e.tick,e.payload[0]))
        else:
            need(len(e.payload)==1 and e.payload[0] in ("idle","decode","parse"),"profile-format")
            need(e.tick in TARGET and e.tick not in profiles,"profile-opportunity")
            profiles[e.tick]=e.payload[0]
    vis=Counter(profiles.values())
    def rate(n,d):
        return str(Fraction(n,d)) if d else None
    return {"mode":c.mode,"window":[START,END],"planned_work":c.expected_work,
            "metrics":{"cumulative_boundaries":[c.metric_left,c.metric_right],"delta":delta},
            "logs":{"visible":sorted(logs),"explicitly_lost_records":c.log_loss}
                if "logs" in enabled else None,
            "traces":{"enclosed":sorted(spans),"cross_window":sorted(crossings)}
                if "traces" in enabled else None,
            "profiles":{"planned_samples":len(TARGET),"observed_samples":len(profiles),
                        "missing_ticks":sorted(set(TARGET)-set(profiles)),"stack_counts":dict(vis),
                        "decode_observed_share":rate(vis["decode"],len(profiles)),
                        "decode_scheduled_share_bounds":[rate(vis["decode"],len(TARGET)),
                         rate(vis["decode"]+len(TARGET)-len(profiles),len(TARGET))]}
                if "profiles" in enabled else None,
            "excluded":excluded}

def show():
    a,i,o=map(report,(ACTIVE,IDLE,OFF))
    need(a["metrics"]["delta"]==3 and len(a["logs"]["visible"])==2 and
         a["logs"]["explicitly_lost_records"]==1,"active-count")
    need(a["traces"]=={"enclosed":[("A",1),("B",7)],"cross_window":["C"]},"trace-window")
    need(a["profiles"]["decode_observed_share"]=="1/4" and
         a["profiles"]["decode_scheduled_share_bounds"]==["1/5","2/5"],"active-profile")
    need(i["metrics"]["delta"]==0 and i["logs"]["visible"]==[] and i["profiles"]["stack_counts"]=={"idle":5},
         "idle-state")
    need(all(o[k] is None for k in ("logs","traces","profiles")) and o["metrics"]["delta"] is None,"off")
    need(report(replace(ACTIVE,records=tuple(reversed(RECORDS))))==a,"row-order")
    checks=[]
    def alter(ix,**kv):
        return replace(ACTIVE,records=RECORDS[:ix]+(replace(RECORDS[ix],**kv),)+RECORDS[ix+1:])
    changes=(
        ("capture-context",replace(ACTIVE,scope=("different",))),
        ("mode",replace(ACTIVE,mode="idle")),
        ("enabled-set",replace(ACTIVE,enabled=CHANNELS+("logs",))),
        ("workload-count",replace(ACTIVE,expected_work=True)),
        ("zero-work-context",replace(ACTIVE,mode="zero-work-observers-on")),
        ("observers-off-context",replace(OFF,expected_work=0)),
        ("workload-enabled-context",replace(ACTIVE,enabled=("metrics",))),
        ("counter-epoch",replace(ACTIVE,metric_epoch=(3,4))),
        ("counter-bounds",replace(ACTIVE,metric_right=19)),
        ("disabled-counter-payload",replace(OFF,metric_left=0)),
        ("log-loss",replace(ACTIVE,log_loss=-1)),
        ("disabled-log-loss",replace(OFF,log_loss=0)),
        ("record-context",alter(0,context=("other",))),
        ("record-channel",replace(OFF,records=(RECORDS[0],))),
        ("timestamp",alter(0,tick=True)),
        ("token",alter(1,token=RECORDS[0].token)),
        ("span",alter(3,payload=("A",41))),
        ("log-format",alter(0,payload=("A","made-up"))),
        ("profile-format",alter(6,payload=("unknown",))),
        ("profile-opportunity",alter(6,tick=42)),
    )
    for why,c in changes:
        try:
            report(c)
        except Rejected as e:
            need(str(e)==why,"negative-wrong-reason")
            checks.append(why)
        else:
            raise Rejected("negative-accepted")
    grid=0
    # Exhaust all observed pairs of state and loss on 5 planned sample sites.
    for cells in itertools.product(("decode","other","missing"),repeat=len(TARGET)):
        n=cells.count("decode")
        m=cells.count("missing")
        possibilities=[n+sum(bits)
                       for bits in itertools.product((0,1),repeat=m)]
        need((min(possibilities),max(possibilities))==(n,n+m),"completion-bound")
        grid+=1
    return {"schema":"lo002.four-signals.v1","workload":a,"zero_work":i,"observers_off":o,
            "negative_cases":checks,"finite_profile_combinations":grid}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: signals.py --report")
    print(json.dumps(show(),sort_keys=True,separators=(",",":")))
