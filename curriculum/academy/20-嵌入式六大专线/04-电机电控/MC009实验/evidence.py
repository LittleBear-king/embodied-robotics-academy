"""Synthetic provenance gate, intentionally does not rank parameter values."""
from dataclasses import dataclass
from math import isfinite
@dataclass(frozen=True)
class Entry:
    name:str
    value:float
    unit:str
    kind:str
    revision:str
    scenario:str
    source:str

def select(entries,name,unit,revision,scenario,required_kind):
    kinds={'measurement','specification','candidate'}
    if required_kind not in kinds or not all((name,unit,revision,scenario)):
        raise ValueError("invalid query")
    accepted=[]
    for x in entries:
        if x.kind not in kinds or not x.source or not isfinite(x.value):
            raise ValueError("invalid entry")
        if (x.name,x.unit,x.revision,x.scenario,x.kind)==(name,unit,revision,scenario,required_kind):
            accepted.append(x)
    vals={x.value for x in accepted}
    sources=tuple(sorted({x.source for x in accepted}))
    if len(vals)>1: return 'review',None,sources
    if not vals: return 'missing',None,()
    return 'available',next(iter(vals)),sources
if __name__=='__main__':
    s=[
      Entry('R',2,'ohm','candidate','v0','cold','worksheet')]
    print(select(s,'R','ohm','v0','cold','measurement'))
    print(select(s,'R','ohm','v0','cold','candidate'))
