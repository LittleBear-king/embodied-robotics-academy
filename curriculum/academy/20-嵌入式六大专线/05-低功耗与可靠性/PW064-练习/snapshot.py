"""Synthetic exhibition-card proofs only; no device, persistence, or fault injection."""
from itertools import product

BASE = ("gray", "thin")
NEXT = ("green", "wide")
MARKS = ("current", "foreign", None)
ORDER = ("left", "right", "seal", "old")

def conclude(snapshot):
    a,b,seal,old = snapshot
    gaps = tuple(key for key,val in zip(ORDER[:3],snapshot[:3]) if val!="current")
    if not gaps:
        return "new",NEXT,gaps
    return ("old",BASE,gaps) if old=="current" else ("unknown",None,gaps)

def independent(snapshot):
    definitions = {
        "left": ("new","shade"),
        "right": ("new","outline"),
        "seal": ("new","binding"),
        "old": ("old","whole"),
    }
    evidence = {definitions[label] for label,val in zip(ORDER,snapshot) if val=="current"}
    requirements={"new":{("new",k) for k in ("shade","outline","binding")},
                  "old":{("old","whole")}}
    allowed = [label for label in ("new","old") if requirements[label]<=evidence]
    winner=next(iter(allowed),"unknown")
    by_label={"old":BASE,"new":NEXT,"unknown":None}
    gaps=tuple(label for label in ORDER[:-1] if definitions[label] not in evidence)
    return winner,by_label[winner],gaps

def need(flag,case):
    if not flag:
        raise RuntimeError(case)

def main():
    c,f,n=MARKS
    rows=(
       ((n,n,n,c),("old",BASE,("left","right","seal"))),
       ((c,n,n,c),("old",BASE,("right","seal"))),
       ((c,c,n,c),("old",BASE,("seal",))),
       ((c,c,c,c),("new",NEXT,())),
       ((c,n,c,c),("old",BASE,("right",))),
       ((c,f,c,c),("old",BASE,("right",))),
       ((c,f,c,n),("unknown",None,("right",))),
       ((c,c,c,n),("new",NEXT,())),
       ((c,c,f,c),("old",BASE,("seal",))),
       ((n,n,n,f),("unknown",None,("left","right","seal"))),
    )
    for snap, answer in rows:
        need(conclude(snap)==independent(snap)==answer,("anchor",snap))
    ngrid=0
    for snap in product(MARKS,repeat=4):
        ans=conclude(snap)
        need(ans==independent(snap),("grid",snap))
        need(ans[1] in (BASE,NEXT,None),("mixed",snap))
        if snap[3]==c:
            need(ans[1] in (BASE,NEXT),("old available",snap))
        ngrid+=1
    paths=0
    for order in ((0,1,2),(1,0,2)):
        tape=[None,None,None,c]
        for offset,k in enumerate(order):
            need(conclude(tuple(tape))[:2]==("old",BASE),("prior",order,offset))
            tape[k]=c
            paths+=1
        need(conclude(tuple(tape))[:2]==("new",NEXT),("sealed",order))
        paths+=1
    print(f"anchors={len(rows)} snapshots={ngrid} prefix_witnesses={paths} hardware=not-run")
    print("frozen example:",conclude((c,f,c,c)))
if __name__ == "__main__":
    main()
