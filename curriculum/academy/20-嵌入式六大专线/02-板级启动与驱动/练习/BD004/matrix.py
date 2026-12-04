"""Synthetic reset matrix. No hardware or operating system I/O."""
from dataclasses import dataclass

@dataclass(frozen=True)
class State:
    mux: str
    output: str
    internal: str
    external: str
    powered: bool | None

def classify(s):
    if s.output not in ('low','high','z','unknown') or set((s.internal,s.external))-{'up','down','none','unknown'}:
        raise ValueError("invalid pad drive or pull")
    if s.powered is None: return "domain-unconfirmed"
    if not s.powered: return "pad-domain-off"
    if s.output == 'unknown' or 'unknown' in (s.internal,s.external):
        return "unknown"
    if s.output != 'z': return 'actively-'+s.output
    pulls = set((s.internal,s.external))-{'none'}
    return {frozenset():'floating',frozenset({'up'}):'bias-up',
            frozenset({'down'}):'bias-down',
            frozenset({'up','down'}):'opposing-bias'}[frozenset(pulls)]

def matrix(rows):
    answer = {}
    for pad, reset, stage, state in rows:
        key = pad, reset, stage
        if key in answer: raise ValueError(f"duplicate {key}")
        answer[key] = state.mux, classify(state)
    return answer

if __name__ == "__main__":
    rows = [
        ('PA2','cold','asserted',State('gpio','z','none','up',True)),
        ('PA2','warm','asserted',State('unknown','unknown','unknown','up',True)),
        ('PA2','cold','configured',State('uart','high','none','up',True)),
        ('PB1','cold','asserted',State('analog','z','none','none',False)),
    ]
    for k,v in matrix(rows).items(): print(*k,*v)
