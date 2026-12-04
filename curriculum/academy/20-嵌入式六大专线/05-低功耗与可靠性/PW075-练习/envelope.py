"""Synthetic enclosure envelopes only; no sensor, moisture, dust, or device access."""
from itertools import product

INTERVALS=(None,(0,0),(0,1),(1,1),(1,3),(2,2),(3,4))
LABELS=("seen","excluded",None)
SCOPES=("matching","other",None)

def decide(surface, dew, alignment, dust, shell):
    if surface is None or dew is None or alignment!="matching":
        gap=None
        condensation="unresolved"
    else:
        gap=(surface[0]-dew[1],surface[1]-dew[0])
        condensation="above" if gap[0]>0 else "at-or-below" if gap[1]<=0 else "mixed"
    particle={"seen":"exposure-seen","excluded":"exposure-excluded",None:"exposure-unknown"}[dust]
    scope={"matching":"named-scope-only","other":"different-scope",None:"scope-unknown"}[shell]
    return gap,condensation,particle,scope

def scale(interval):
    return () if interval is None else range(interval[0],interval[1]+1)

def independent(surface,dew,alignment,dust,shell):
    pairings=tuple(product(scale(surface),scale(dew))) if alignment=="matching" else ()
    if not pairings:
        gap,cond=None,"unresolved"
    else:
        values=[s-d for s,d in pairings]
        violations=frozenset(s<=d for s,d in pairings)
        gap=min(values),max(values)
        cond={frozenset((True,)):"at-or-below",frozenset((False,)):"above",
              frozenset((False,True)):"mixed"}[violations]
    return gap,cond,("exposure-seen","exposure-excluded","exposure-unknown")[LABELS.index(dust)],(
        "named-scope-only","different-scope","scope-unknown")[SCOPES.index(shell)]

def need(ok,case):
    if not ok:
        raise RuntimeError(case)

def main():
    anchors=(
        (((2,2),(1,1),"matching","seen","matching"),((1,1),"above","exposure-seen","named-scope-only")),
        (((2,2),(2,2),"matching","excluded",None),((0,0),"at-or-below","exposure-excluded","scope-unknown")),
        (((0,1),(2,2),"matching",None,"other"),((-2,-1),"at-or-below","exposure-unknown","different-scope")),
        (((1,3),(2,2),"matching","seen",None),((-1,1),"mixed","exposure-seen","scope-unknown")),
        (((3,4),(2,2),"other","seen","matching"),(None,"unresolved","exposure-seen","named-scope-only")),
        (((2,2),None,"matching","excluded","matching"),(None,"unresolved","exposure-excluded","named-scope-only")),
        (((1,1),(0,1),"matching",None,None),((0,1),"mixed","exposure-unknown","scope-unknown")),
        (((3,4),(0,1),None,None,"other"),(None,"unresolved","exposure-unknown","different-scope")),
    )
    for args,answer in anchors:
        need(decide(*args)==independent(*args)==answer,("anchor",args))
    n=0
    for s,d,a,t,k in product(INTERVALS,INTERVALS,SCOPES,LABELS,SCOPES):
        result=decide(s,d,a,t,k)
        need(result==independent(s,d,a,t,k),("grid",s,d,a,t,k))
        need(result[:2]==decide(s,d,a,None,None)[:2],("independent scopes",s,d,a,t,k))
        n+=1
    print(f"anchors={len(anchors)} cases={n} hardware=not-run")
    print("named enclosure scope, no matching pair:",decide((3,4),(2,2),"other","seen","matching"))
if __name__ == "__main__":
    main()
