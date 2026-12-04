"""输入仅为合成观察，不收集自身或他人运行状态。"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Event:
    run:str
    subject:str
    phase:str
    axis:str
    value:str
    source:str

@dataclass(frozen=True)
class Claim:
    subject:str
    phase:str
    axis:str
    required:str
    source:str

def assess(run, claims, events):
    out={}
    for c in claims:
        key=(c.subject,c.phase,c.axis)
        if key in out: raise ValueError('duplicate claim')
        evidence={e.value for e in events if (e.run,e.subject,e.phase,e.axis,e.source)
                  ==(run,c.subject,c.phase,c.axis,c.source)}
        out[key]=('conflict' if len(evidence)>1 else 'unknown' if not evidence else
                  'pass' if c.required in evidence else 'fail')
    return out

def gate(rows):
    if not rows: raise ValueError('empty gate')
    values=set(rows.values())
    if not values<={'fail','conflict','unknown','pass'}: raise ValueError('invalid result')
    if 'fail' in values:return 'reject'
    if values & {'unknown','conflict'}:return 'pending'
    return 'accept'
