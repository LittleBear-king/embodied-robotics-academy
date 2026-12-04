#!/usr/bin/env python3
"""Deterministic Robot Adapter stand-in. No bus, file or network writes."""
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Request:
    identity: str
    value: int
    use_before: int

@dataclass(frozen=True)
class Observation:
    identity: str
    tick: int
    actual: int

class Fake:
    def __init__(self, mode):
        if mode not in ('moves','ack_only','silence','delayed','drop_ack'):
            raise ValueError('scenario')
        self.mode=mode
        self.target=None
    def issue(self,r,tick):
        if self.target is not None:
            return 'busy'
        if tick>=r.use_before:
            return 'expired'
        self.target=r
        return 'ack_missing' if self.mode=='drop_ack' else 'accepted'
    def observe(self,tick):
        req=self.target
        if req is None or tick>=req.use_before or self.mode=='silence':
            return None
        v=req.value if self.mode in ('moves','drop_ack') or self.mode=='delayed' and tick>=5 else 0
        return Observation(req.identity,tick,v)

def decide(reply,obs,req,window):
    lo,hi=window
    if lo>hi: raise ValueError('reversed window')
    if reply in ('busy','expired'):
        return 'not_admitted'
    rec=[x for x in obs if x is not None and x.identity==req.identity and lo<=x.tick<=hi]
    if len({x.tick for x in rec})!=len(rec):
        return 'unknown'
    if reply!='accepted':
        return 'unknown'
    if not rec:
        return 'unknown'
    latest=max(rec,key=lambda x:x.tick)
    return 'target_observed' if latest.actual==req.value else 'not_observed_at_target'

def fixture():
    r=Request('synthetic-2',7,12)
    out={}
    for m in ('moves','ack_only','silence','delayed','drop_ack'):
        f=Fake(m)
        reply=f.issue(r,0)
        obs=[f.observe(t) for t in range(1,7)]
        out[m]={'reply':reply,'ending_at_4':decide(reply,obs,r,(1,4)),
                'ending_at_6':decide(reply,obs,r,(1,6)),
                'seen':sum(o is not None for o in obs)}
    return out

if __name__=='__main__':
    print(json.dumps(fixture(),sort_keys=True,indent=2))
