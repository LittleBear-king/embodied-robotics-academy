from dataclasses import dataclass

SCOPE = ('fixture-sensor','era2','map-a','review-5')

@dataclass(frozen=True)
class Card:
    seq: int
    content: str
    lo: int
    hi: int
    receipt: int
    scope: tuple[str,str,str,str] = SCOPE

@dataclass(frozen=True)
class Decision:
    arrival: str
    age: str
    identity: str
    disposition: str

def assess(seen, card, cutoff=6, use=8, max_age=4, scope=SCOPE):
    """A pure paper-card classifier. No robot, network, or wall clock."""
    if (any(type(x) is not int for x in (cutoff,use,max_age))
            or not 0 <= cutoff <= use or max_age < 0):
        raise ValueError('invalid paper contract')
    if card.scope != scope:
        return seen, Decision('unknown','unknown','not_checked','scope_unproved')
    if (any(type(n) is not int for n in (card.seq,card.lo,card.hi,card.receipt))
            or card.seq < 0 or not 0 <= card.lo <= card.hi
            or card.receipt < 0 or not isinstance(card.content,str) or not card.content.strip()):
        return seen, Decision('unknown','unknown','not_checked','invalid_card')
    if card.receipt > use:
        return seen, Decision('not_seen','unknown','not_checked','out_of_snapshot')
    reception = 'on_time' if card.receipt <= cutoff else 'late'
    if card.hi > card.receipt:
        return seen, Decision(reception,'unknown','not_checked','order_unproved')
    youngest,oldest = use-card.hi,use-card.lo
    age = 'fresh' if oldest <= max_age else 'expired' if youngest > max_age else 'age_unproved'
    key = (card.scope,card.seq)
    signature = (card.content,card.lo,card.hi)
    if key in seen:
        ident = 'duplicate' if seen[key] == signature else 'conflict'
        return seen, Decision(reception,age,ident,'hold')
    admitted = reception == 'on_time' and age == 'fresh'
    return {**seen,key:signature},Decision(reception,age,'first','paper_admitted' if admitted else 'hold')
