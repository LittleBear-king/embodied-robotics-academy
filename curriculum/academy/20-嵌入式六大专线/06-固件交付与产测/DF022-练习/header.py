"""Audit inert paper cards. No binary parser, real format, signing, or device I/O."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Card:
    schema:int=1
    head:int=3
    body:int=5
    trailer:int=2
    observed:int=10
    target:str="paper-blue"
    version:tuple=(2,10,0)

def judge(c):
    if type(c.schema) is not int or c.schema!=1:
        return "SCHEMA"
    if any(type(x) is not int for x in (c.head,c.body,c.trailer,c.observed)):
        return "TYPE"
    if c.head!=3 or c.body<1 or c.trailer!=2 or c.observed>12:
        return "LENGTH"
    if c.body != c.observed-c.head-c.trailer:
        return "LENGTH"
    if c.target!="paper-blue":
        return "TARGET"
    if not (type(c.version) is tuple and len(c.version)==3
            and all(type(n) is int and 0<=n<=99 for n in c.version)):
        return "VERSION"
    return "REVIEW_ONLY" if (2,10,0)<=c.version<(3,0,0) else "VERSION"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
base=Card()
fixed=(
    (base,"REVIEW_ONLY"),
    (replace(base,body=7,observed=12),"REVIEW_ONLY"),
    (replace(base,body=8,observed=13),"LENGTH"),
    (replace(base,observed=9),"LENGTH"),
    (replace(base,observed=11),"LENGTH"),
    (replace(base,body=True),"TYPE"),
    (replace(base,target="blue"),"TARGET"),
    (replace(base,version=(2,9,99)),"VERSION"),
    (replace(base,version=(3,0,0)),"VERSION"),
    (replace(base,schema=2),"SCHEMA"),
    (replace(base,schema=True),"SCHEMA"),
    (replace(base,version=(2,"10",0)),"VERSION"),
)
for i,(c,want) in enumerate(fixed,1):
    check(judge(c),want)
    print(i,want)

count=0
allowed={(h,3+h+2) for h in range(1,8)}
versions={(2,n,p) for n in range(10,100) for p in range(100)}
for schema,h,n,target,v in product(
     (1,2),range(1,10),range(5,15),("paper-blue","paper-red"),
     ((2,9,99),(2,10,0),(2,99,99),(3,0,0))):
    labels=[label for label,ok in zip(
       ("SCHEMA","LENGTH","TARGET","VERSION","REVIEW_ONLY"),
       (schema==1,(h,n) in allowed,target=="paper-blue",v in versions,False))
       if not ok]
    check(judge(Card(schema,3,h,2,n,target,v)),labels[0])
    count+=1
print(f"PASS {len(fixed)} fixed, {count} independent")
