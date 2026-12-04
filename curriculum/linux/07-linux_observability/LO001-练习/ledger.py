"""Finite offline witnesses. No device, tracefs, network, or privileged access."""
from dataclasses import dataclass
import json

def samples(active, ticks):
    return [sum(a <= t < b for a, b in active) for t in ticks]

@dataclass(frozen=True)
class Completion:
    boot: str
    ep: str
    token: int
    t: int
    status: int
    actual: int

@dataclass(frozen=True)
class Transfer:
    boot: str
    ep: str
    token: int
    t: int
    requested: int

def completion_label(s, completions):
    if type(s.requested) is not int or s.requested < 0: raise ValueError("bad request")
    hits = [c for c in completions if (c.boot,c.ep,c.token)==(s.boot,s.ep,s.token) and c.t>s.t]
    if not hits: return "unknown_no_matched_completion"
    if len(hits)!=1: return "unknown_ambiguous_completion"
    c=hits[0]
    if not 0 <= c.actual <= s.requested: return "unknown_invalid_length"
    if c.status != 0: return "failed_status"
    return "full" if c.actual == s.requested else "short"

def account(attempted, exported, discarded):
    if len(exported) != len(set(exported)): raise ValueError("duplicate identities")
    if min(attempted, discarded)<0 or len(exported)+discarded>attempted:
        raise ValueError("inconsistent counting scope")
    return dict(attempted=attempted, exported=len(exported), discarded=discarded,
                unresolved=attempted-len(exported)-discarded)

def fixture():
    intervals=[(2,5),(11,14)]
    s=Transfer("B1","bulk-out-2",9,10,8)
    def row(status,actual,**x):
        fields=dict(boot=s.boot,ep=s.ep,token=s.token,t=12,status=status,actual=actual)
        fields.update(x)
        return Completion(**fields)
    cases={"complete":[row(0,8)],"failed":[row(-71,0)],"short":[row(0,3)],
           "missing":[],"prior_boot":[row(0,8,boot="B0")],
           "duplicate_id":[row(0,8),row(-71,0,t=15)]}
    return {
        "idle_samples":samples([],range(0,21,10)),
        "busy_samples":samples(intervals,range(0,21,10)),
        "busy_samples_shifted":samples(intervals,[3,13]),
        "busy_total_ms":sum(b-a for a,b in intervals),
        "record_ledger":account(6,["r1","r2","r5"],2),
        "usb_scope":{k:{"write_accepted":8,"drain_exit":0,
                        "host_completion":completion_label(s,v),"wire":"unknown"}
                     for k,v in sorted(cases.items())}}
if __name__=="__main__":
    print(json.dumps(fixture(),sort_keys=True,indent=2))
