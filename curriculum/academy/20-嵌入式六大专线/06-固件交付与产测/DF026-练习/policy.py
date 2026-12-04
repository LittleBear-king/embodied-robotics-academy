"""Paper-only upgrade policy classification; no commits, I/O, signatures or device."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Case:
    identity:str="paper-a"
    generation:int=3
    sequence:int=11
    source:str="qualified"
    capacity:int=7
    size:int=7
    blocked:bool=False

def decide(c):
    if c.blocked:
        return "DENY", "veto"
    if c.identity!="paper-a":
        return "DENY", "identity"
    if type(c.generation) is not int or c.generation!=3 or c.source!="qualified":
        return "HOLD", "evidence"
    if any(type(n) is not int for n in (c.sequence,c.capacity,c.size)):
        return "DENY", "type"
    if c.sequence<=10:
        return "DENY", "sequence"
    if not 0<c.size<=c.capacity:
        return "DENY", "space"
    return "PAPER_ALLOW", "no_operation"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
c=Case()
fixed=(
    (c,("PAPER_ALLOW","no_operation")),
    (replace(c,sequence=10),("DENY","sequence")),
    (replace(c,sequence=9),("DENY","sequence")),
    (replace(c,identity="paper-b"),("DENY","identity")),
    (replace(c,generation=2),("HOLD","evidence")),
    (replace(c,source="unverified"),("HOLD","evidence")),
    (replace(c,size=8),("DENY","space")),
    (replace(c,size=0),("DENY","space")),
    (replace(c,size=True),("DENY","type")),
    (replace(c,blocked=True,source="unverified"),("DENY","veto")),
)
for i,(row,want) in enumerate(fixed,1):
    check(decide(row),want)
    print(i,*want)

count=0
for i,g,n,e,s,v in product(("paper-a","paper-b"),(2,3),range(9,13),
                            ("qualified","unverified"),range(9),(False,True)):
    requirements=(not v,i=="paper-a",(g,e)==(3,"qualified"),n in {11,12},
                  s in {1,2,3,4,5,6,7},False)
    truth=(("DENY","veto"),("DENY","identity"),("HOLD","evidence"),
           ("DENY","sequence"),("DENY","space"),("PAPER_ALLOW","no_operation"))
    want=next(t for ok,t in zip(requirements,truth) if not ok)
    check(decide(Case(i,g,n,e,7,s,v)),want)
    count+=1
print(f"PASS {len(fixed)} fixed, {count} independent")
