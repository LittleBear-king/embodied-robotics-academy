"""Offline diagnostic resource ownership, synthetic labels and intervals."""
from dataclasses import dataclass
from itertools import combinations

@dataclass(frozen=True)
class Claim:
    net: str
    agent: str
    role: str
    earliest: int
    latest: int
    scenario: str

def review(claims):
    claims=list(claims)
    for c in claims:
        if c.role not in {"drive","listen","unresolved","bias"} or c.earliest>=c.latest:
            raise ValueError("invalid claim")
    notes=[]
    for a,b in combinations(claims,2):
        if (a.net,a.scenario)!=(b.net,b.scenario) or a.agent==b.agent:
            continue
        lo,hi=max(a.earliest,b.earliest),min(a.latest,b.latest)
        if lo>=hi: continue
        roles={a.role,b.role}
        status=("drive-contention" if roles=={"drive"} else
                "missing-evidence" if "unresolved" in roles else
                "loading-review" if "bias" in roles else None)
        if status:
            notes.append((a.scenario,a.net,lo,hi,status))
    return notes

if __name__=="__main__":
    demo=[Claim('status','fixture','drive',0,5,'attached'),
          Claim('status','app','drive',3,10,'attached'),
          Claim('status','app','drive',3,10,'isolated')]
    print(*review(demo),sep='\n')
