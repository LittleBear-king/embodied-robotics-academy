"""Paper-token evidence only; no device statuses, thresholds, or control."""
from dataclasses import dataclass, replace
from itertools import product


@dataclass(frozen=True)
class Mark:
    kind: str
    low: int
    high: int
    epoch: str = "paper-e1"
    endpoint: str = "paper-desk"
    origin: str = "held-paper-source"
    dimension: str = "paper-tick"


Q = Mark("request", 1, 2, origin="paper-request")
A = Mark("receipt", 3, 4, origin="paper-receipt")
W = Mark("independent-observation",5,6,origin="paper-observer")
LIMIT = 5


def algebra(q,a,w):
    every = q.high<=a.low and a.high<=w.low and w.high-q.low<=LIMIT
    may = False
    for start in range(q.low,q.high+1):
        first_receipt=max(a.low,start)
        last_witness=min(w.high,start+LIMIT)
        may |= (first_receipt<=a.high and
                max(w.low,first_receipt)<=last_witness)
    return every,may


def reference(q,a,w):
    outcomes = tuple(s<=r<=z and z-s<=LIMIT for s,r,z in product(
        range(q.low,q.high+1),range(a.low,a.high+1),range(w.low,w.high+1)))
    return all(outcomes),any(outcomes)


def inspect(q,a,w):
    if w is None:
        return "NO_INDEPENDENT_PAPER_OBSERVATION"
    if (q.kind,a.kind,w.kind)!=("request","receipt","independent-observation"):
        return "ROLE_MISMATCH"
    if w.origin in (q.origin,a.origin):
        return "NO_INDEPENDENT_PAPER_OBSERVATION"
    if any((x.epoch,x.endpoint,x.dimension)!=("paper-e1","paper-desk","paper-tick")
           for x in (q,a,w)):
        return "SCOPE_MISMATCH"
    if any(type(x.low) is not int or type(x.high) is not int or x.low>x.high
           for x in (q,a,w)):
        return "INVALID_INTERVAL"
    every,may=algebra(q,a,w)
    if (every,may)!=reference(q,a,w):
        raise RuntimeError("inequality and whole finite witnesses disagree")
    return "ALL_WORLDS" if every else "SOME_WORLDS" if may else "NO_WORLD"


cases=(
    ("proved-paper-order", Q,A,W,"ALL_WORLDS"),
    ("partly-within-window",Q,A,replace(W,high=7),"SOME_WORLDS"),
    ("known-too-late",Q,A,replace(W,low=8,high=9),"NO_WORLD"),
    ("observed-before-receipt",Q,replace(A,low=6,high=7),replace(W,low=3,high=4),"NO_WORLD"),
    ("receipt-only",Q,A,None,"NO_INDEPENDENT_PAPER_OBSERVATION"),
    ("copied-receipt",Q,A,replace(W,origin=A.origin),"NO_INDEPENDENT_PAPER_OBSERVATION"),
    ("swapped-role",A,Q,W,"ROLE_MISMATCH"),
    ("different-epoch",Q,A,replace(W,epoch="paper-e2"),"SCOPE_MISMATCH"),
    ("different-object",Q,A,replace(W,endpoint="other-paper-desk"),"SCOPE_MISMATCH"),
    ("different-quantity",Q,A,replace(W,dimension="paper-score"),"SCOPE_MISMATCH"),
    ("reversed-band",Q,A,replace(W,low=7,high=6),"INVALID_INTERVAL"),
)
for label,q,a,w,expected in cases:
    state=inspect(q,a,w)
    if state!=expected:
        raise RuntimeError(f"{label}: {state} != {expected}")
    print(f"{label}: {state}")

same_offset={4+z-(1+z) for z in (-1,1)}
independent_offset={4+w-(1+q) for q,w in product((-1,1),repeat=2)}
if same_offset!={3} or independent_offset!={1,3,5}:
    raise RuntimeError("common-origin support check")
print(f"paper-common-offset: identical={sorted(same_offset)}; independent={sorted(independent_offset)}")
