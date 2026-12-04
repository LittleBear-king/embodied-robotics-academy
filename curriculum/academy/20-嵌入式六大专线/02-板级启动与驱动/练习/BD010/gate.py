"""Synthetic first-article gate. No hardware or file I/O."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Fact:
    item:str
    kind:str
    rev:str
    scenario:str
    valid:bool
def gate(required, facts, rev, scenario):
    rows={}
    for item,kind in required.items():
        match=[f.valid for f in facts if
               (f.item,f.kind,f.rev,f.scenario)==(item,kind,rev,scenario)]
        rows[item]= ("missing" if not match else "conflict" if min(match)!=max(match)
                     else "supported" if match[0] else "failed")
    return all(v=="supported" for v in rows.values()) and bool(rows), rows
if __name__=="__main__":
    print(gate({'net':'drawing','settle':'timing'},
               [Fact('net','drawing','r1','cold',True),
                Fact('settle','drawing','r1','cold',True)],'r1','cold'))
