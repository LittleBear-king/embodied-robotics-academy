"""An invented low-label predicate over paper bands, no real voltage or controls."""
from itertools import product, groupby


BOUNDARY = 5  # A fictional paper category marker, not a physical rating.
SPAN = 2


def symbols(bands):
    states=[]
    for band in bands:
        if band is None:
            states.append("?")
            continue
        lo,hi=band
        if type(lo) is not int or type(hi) is not int or lo>hi:
            raise ValueError("invalid fictional band")
        states.append("L" if hi<BOUNDARY else "N" if lo>=BOUNDARY else "?")
    return tuple(states)


def maximal_group(bits):
    return max((sum(1 for _ in vals) for low,vals in groupby(bits) if low),default=0)


def longest_stream(bits):
    longest=current=0
    for v in bits:
        current=current+1 if v else 0
        longest=max(longest,current)
    return longest


def analytic(states):
    return (longest_stream(s=="L" for s in states),
            longest_stream(s!="N" for s in states))


def exhaustive(states,bounds=None):
    possible = tuple((True,) if s=="L" else (False,) if s=="N" else (False,True)
                     for s in states)
    scores=tuple(maximal_group(bits) for bits in product(*possible)
                 if bounds is None or sum(bits)<=bounds)
    if not scores:
        return None
    return min(scores),max(scores)


def inspect(bands,point,epoch,unit):
    if point!="paper-view":
        return "POINT_MISMATCH"
    if epoch!="paper-e1":
        return "EPOCH_MISMATCH"
    if unit!="paper-level":
        return "UNIT_MISMATCH"
    state=symbols(bands)
    if not state:
        return "NO_OBSERVATION_SCOPE"
    lo,hi=analytic(state)
    if (lo,hi)!=exhaustive(state):
        raise RuntimeError("monotone and enumerated bounds diverge")
    decision=("PAPER_WITNESS_IN_ALL" if lo>=SPAN else
              "PAPER_WITNESS_IN_NONE" if hi<SPAN else "PAPER_UNRESOLVED")
    return "".join(state),lo,hi,decision


cases=(
    ("fully-witnessed",((2,4),(1,4),(5,6)),"paper-view","paper-e1","paper-level",
     ("LLN",2,2,"PAPER_WITNESS_IN_ALL")),
    ("boundary-equality-is-not-low",((2,4),(5,5),(2,4)),"paper-view","paper-e1","paper-level",
     ("LNL",1,1,"PAPER_WITNESS_IN_NONE")),
    ("straddling-band",((2,4),(4,6),(5,9)),"paper-view","paper-e1","paper-level",
     ("L?N",1,2,"PAPER_UNRESOLVED")),
    ("missing-cannot-form-witness",((1,4),None,(1,4)),"paper-view","paper-e1","paper-level",
     ("L?L",1,3,"PAPER_UNRESOLVED")),
    ("none-known", (None,None),"paper-view","paper-e1","paper-level",("??",0,2,"PAPER_UNRESOLVED")),
    ("empty",(),"paper-view","paper-e1","paper-level","NO_OBSERVATION_SCOPE"),
    ("wrong-view",((1,4),),"other","paper-e1","paper-level","POINT_MISMATCH"),
    ("wrong-epoch",((1,4),),"paper-view","paper-e2","paper-level","EPOCH_MISMATCH"),
    ("wrong-unit",((1,4),),"paper-view","paper-e1","other","UNIT_MISMATCH"),
)
for label,bands,point,epoch,unit,expected in cases:
    got=inspect(bands,point,epoch,unit)
    if got!=expected:
        raise RuntimeError(label+" unexpected outcome")
    print(f"{label}: {got}")
unrestricted=exhaustive(("?","?"))
restricted=exhaustive(("?","?"),bounds=1)
if (unrestricted,restricted)!=((0,2),(0,1)):
    raise RuntimeError("shared restriction counterexample wrong")
print(f"alternative-paper-rule: independent={unrestricted}; mutually-exclusive-lows={restricted}")
