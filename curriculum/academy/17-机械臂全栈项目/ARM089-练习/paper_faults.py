from dataclasses import dataclass

@dataclass(frozen=True)
class Faults:
    drop_feedback: bool
    fails_closure: bool
    target_absent: bool

@dataclass(frozen=True)
class Truth:
    closed: bool
    present: bool
    held: bool

@dataclass(frozen=True)
class Evidence:
    closed: bool | None
    present: bool | None
    held: bool | None

@dataclass(frozen=True)
class Decision:
    disposition: str
    reasons: frozenset[str]

def make_paper_case(faults, see_presence=True, see_hold=True):
    if any(type(b) is not bool for b in (faults.drop_feedback,faults.fails_closure,
                                       faults.target_absent,see_presence,see_hold)):
        raise ValueError('synthetic switches are boolean')
    c,p=not faults.fails_closure,not faults.target_absent
    h=c and p  # Deliberately narrow toy generator, not a physical model.
    return Truth(c,p,h),Evidence(None if faults.drop_feedback else c,
                                p if see_presence else None,
                                h if see_hold else None)

def read(e):
    if any(v is not None and type(v) is not bool for v in (e.closed,e.present,e.held)):
        raise ValueError('invalid tri-valued paper evidence')
    names=({'unknown':'feedback_missing','false':'not_closed'},
           {'unknown':'presence_unproved','false':'target_absent'},
           {'unknown':'retention_unproved','false':'not_retained'})
    reasons=set()
    for v, table in zip((e.closed,e.present,e.held),names):
        if v is None:
            reasons.add(table['unknown'])
        elif v is False:
            reasons.add(table['false'])
    if e.held is True and (e.closed is False or e.present is False):
        return Decision('conflicting_evidence',frozenset(reasons|{'model_contradiction'}))
    if not reasons:
        return Decision('paper_verified',frozenset())
    if False in (e.closed,e.present,e.held):
        return Decision('confirmed_issue',frozenset(reasons))
    return Decision('unconfirmed',frozenset(reasons))
