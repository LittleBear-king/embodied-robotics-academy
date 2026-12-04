"""Audit made-up inventory records only; no license determination or external access."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Item:
    name: str
    version: str
    digest: str
    origin: str
    declared: str | None
    review: str | None

A = Item("leaf","1","byte-a","origin-a","paper-A","documented")
B = Item("seed","2","byte-b","origin-b","paper-B","documented")
EXPECTED = {x.name:x for x in (A,B)}

def audit(items):
    indexed={x.name:x for x in items}
    if len(indexed)!=len(items) or set(indexed)!=set(EXPECTED):
        return "INVENTORY"
    if any((x.version,x.digest,x.origin)!=(EXPECTED[x.name].version,EXPECTED[x.name].digest,
                                         EXPECTED[x.name].origin) for x in items):
        return "IDENTITY"
    if any(x.declared is None or x.review is None for x in items):
        return "PENDING"
    if any(x.declared!=EXPECTED[x.name].declared or x.review!="documented" for x in items):
        return "REVIEW"
    return "DOCUMENTED_ONLY"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
cases=(
    ((A,B),"DOCUMENTED_ONLY"),
    ((A,),"INVENTORY"),
    ((A,A,B),"INVENTORY"),
    ((replace(A,digest="other"),B),"IDENTITY"),
    ((replace(A,origin="else"),B),"IDENTITY"),
    ((A,replace(B,declared=None)),"PENDING"),
    ((A,replace(B,review=None)),"PENDING"),
    ((A,replace(B,declared="paper-C")),"REVIEW"),
    ((A,replace(B,review="disputed")),"REVIEW"),
)
for i,(items,want) in enumerate(cases,1):
    check(audit(items),want)
    print(i,want)

count=0
for version,digest,origin,declared,review,missing in product(
        (A.version,"9"),(A.digest,"other"),(A.origin,"else"),
        (A.declared,None,"paper-C"),(A.review,None,"disputed"),(False,True)):
    a=Item(A.name,version,digest,origin,declared,review)
    errors={0:missing,1:bool({version!=A.version,digest!=A.digest,origin!=A.origin}-{False}),
            2:None in (declared,review),3:declared!=A.declared or review!=A.review,4:True}
    rank=min(k for k,v in errors.items() if v)
    check(audit((a,) if missing else (B,a)),
          ("INVENTORY","IDENTITY","PENDING","REVIEW","DOCUMENTED_ONLY")[rank])
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
