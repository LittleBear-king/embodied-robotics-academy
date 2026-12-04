"""Paper resource ledger, no image, flash, boot or external operations."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Case:
    plan:str="dual"
    internal:int=15
    external:int=8
    independent:bool=True
    view:str="verified"
    deadline:int=9

def decide(c):
    use, ext, elapsed = {"dual":(15,0,3),"single":(8,0,None),
                         "external":(9,7,8)}[c.plan]
    margin=(c.internal-use,c.external-ext)
    if min(margin)<0:
        return "SPACE",margin
    if elapsed is None or not c.independent:
        return "NO_DECLARED_PATH",margin
    if c.view!="verified":
        return "PENDING_VIEW",margin
    if elapsed>c.deadline:
        return "DEADLINE",margin
    return "PAPER_PATH",margin

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
b=Case()
cases=(
    (b,("PAPER_PATH",(0,8))),
    (replace(b,internal=14),("SPACE",(-1,8))),
    (replace(b,plan="single",internal=8),("NO_DECLARED_PATH",(0,8))),
    (replace(b,plan="external",internal=9,external=7,deadline=8),("PAPER_PATH",(0,0))),
    (replace(b,plan="external",internal=9,external=6),("SPACE",(0,-1))),
    (replace(b,plan="external",internal=9,deadline=7),("DEADLINE",(0,1))),
    (replace(b,plan="external",internal=9,independent=False),("NO_DECLARED_PATH",(0,1))),
    (replace(b,view="unknown"),("PENDING_VIEW",(0,8))),
)
for i,(c,want) in enumerate(cases,1):
    check(decide(c),want)
    print(i,*want)

# Reference consumes explicit integer slots, and admits only a frozen plan set.
words={"dual":("a"*7+"b"*7+"m","",set(range(3))),
       "single":("a"*7+"m","",None),
       "external":("a"*7+"mm","b"*7,set(range(8)))}
count=0
for p,i,e,ind,v,d in product(words,range(7,17),range(6,9),(True,False),
                             ("verified","unknown"),range(2,10)):
    x,y,t=words[p]
    checks=(not x[i:] and not y[e:],ind and t is not None,v=="verified",
            t is not None and t<=set(range(d)),False)
    out=next(a for a,b in zip(("SPACE","NO_DECLARED_PATH","PENDING_VIEW","DEADLINE",
                                "PAPER_PATH"),checks) if not b)
    check(decide(Case(p,i,e,ind,v,d)),(out,(i-len(x),e-len(y))))
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
