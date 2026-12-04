"""Inert symbolic cards, not a firmware parser or device operation."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Card:
    identity:str="paper-1"
    vector:int=4
    count:int=3
    stack:int=28
    entry:int=10
    kind:str="recorded"

def check_card(c):
    if c.identity!="paper-1":
        return "IDENTITY"
    if any(type(n) is not int for n in (c.vector,c.count,c.stack,c.entry)):
        return "TYPE"
    if not (c.vector>=4 and c.vector%4==0 and c.count==3 and c.vector+c.count<=8):
        return "TABLE"
    if not (16<c.stack<=32 and c.stack%4==0 and c.stack-4>=16):
        return "STACK"
    if c.kind!="recorded" or not (8<=c.entry<14 and c.entry%2==0):
        return "ENTRY"
    return "REVIEW_ONLY"

def expect(a,b):
    if a!=b:
        raise AssertionError((a,b))

b=Card()
cases=(
    (b,"REVIEW_ONLY"),
    (replace(b,stack=32),"REVIEW_ONLY"),
    (replace(b,stack=20),"REVIEW_ONLY"),
    (replace(b,stack=16),"STACK"),
    (replace(b,stack=27),"STACK"),
    (replace(b,stack=36),"STACK"),
    (replace(b,vector=5),"TABLE"),
    (replace(b,count=2),"TABLE"),
    (replace(b,count=5),"TABLE"),
    (replace(b,entry=14),"ENTRY"),
    (replace(b,entry=9),"ENTRY"),
    (replace(b,kind="unknown"),"ENTRY"),
    (replace(b,entry=True),"TYPE"),
    (replace(b,identity="paper-2"),"IDENTITY"),
)
for i,(c,want) in enumerate(cases,1):
    expect(check_card(c),want)
    print(i,want)

count=0
for v,n,s,e,k in product(range(3,9),range(2,6),range(15,35),range(7,16),
                         ("recorded","unknown")):
    gates=(
        (v,n)==(4,3),
        s in {20,24,28,32},
        e in {8,10,12} and k=="recorded",
        False)
    expected=next(label for label,good in zip(
        ("TABLE","STACK","ENTRY","REVIEW_ONLY"),gates) if not good)
    expect(check_card(Card("paper-1",v,n,s,e,k)),expected)
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
