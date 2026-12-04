"""Synthetic admissibility and energy planner; says nothing about real sleep modes."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Plan:
    gap:int
    latest:int
    uncertainty:int
    need_link:bool
    retained:bool
    evidence:bool
    pending:bool
def select(p):
    if any(type(v) is not int or v<0 for v in (p.gap,p.latest,p.uncertainty)) or any(type(x) is not bool for x in (p.need_link,p.retained,p.evidence,p.pending)):
        raise ValueError("invalid plan")
    if not p.evidence: return "STAY","PENDING_EVIDENCE",None
    if p.pending: return "STAY","UNACCOUNTED_WORK",None
    if p.need_link or not p.retained: return "STAY","RESOURCE_CONTRACT",None
    if 3+p.uncertainty>p.latest: return "STAY","RESPONSE_DEADLINE",None
    usable=p.gap-p.uncertainty
    if usable<5: return "STAY","NO_CONTIGUOUS_WINDOW",None
    saving=3*usable-30
    if saving<=0: return "STAY","NONPOSITIVE_SAVING",saving
    return "CANDIDATE_DEEP","MODEL_ONLY",saving
if __name__=="__main__":
    from dataclasses import replace
    base=Plan(25,5,1,False,True,True,False)
    tests=[
      (base,("CANDIDATE_DEEP","MODEL_ONLY",42)),
      (replace(base,gap=11),("STAY","NONPOSITIVE_SAVING",0)),
      (replace(base,gap=5),("STAY","NO_CONTIGUOUS_WINDOW",None)),
      (replace(base,latest=3),("STAY","RESPONSE_DEADLINE",None)),
      (replace(base,need_link=True),("STAY","RESOURCE_CONTRACT",None)),
      (replace(base,retained=False),("STAY","RESOURCE_CONTRACT",None)),
      (replace(base,pending=True),("STAY","UNACCOUNTED_WORK",None)),
      (replace(base,evidence=False),("STAY","PENDING_EVIDENCE",None)),
    ]
    for p,w in tests:
        assert select(p)==w
        print(w)
