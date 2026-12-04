"""Offline, synthetic attribution; priority is an ambiguity-preserving rule."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Event:
    source: str
    evidence: str
    episode: int
    scope: str

def attribute(events, episode, scope, priorities):
    picked={}
    for e in events:
        if e.evidence not in {'confirmed','possible','cleared','stale'}:
            raise ValueError("unknown evidence")
        if e.episode!=episode or e.scope!=scope or e.evidence in {'cleared','stale'}:
            continue
        if e.source not in priorities:
            raise ValueError("unknown source")
        key=(priorities[e.source],e.source)
        picked[key]=(e.evidence=='confirmed') or picked.get(key,False)
    if not picked: return 'unattributed',()
    rank=min(r for r,s in picked)
    top=tuple(sorted(s for r,s in picked if r==rank))
    if len(top)==1 and picked[rank,top[0]]:
        return 'primary-in-policy',top
    return 'undetermined',top

if __name__=='__main__':
    p={'supply':0,'pin':1,'watchdog':2}
    for causes in ([Event('supply','possible',3,'main'),Event('watchdog','confirmed',3,'main')],
                   [Event('supply','stale',3,'main'),Event('watchdog','confirmed',3,'main')]):
        print(attribute(causes,3,'main',p))
