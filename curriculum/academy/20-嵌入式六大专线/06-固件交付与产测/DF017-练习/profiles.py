"""Audit fictitious resource ownership and time slots; never touches hardware."""
from itertools import product

def audit(purpose, logging, delay, evidence):
    if not evidence:
        return "UNKNOWN", None
    issues = []
    if purpose == "both":
        issues.append("shared-resource")
    if purpose in ("trace","empty"):
        issues.append("consumer-missing")
    if logging == "sync":
        issues.append("inline-logging")
    ticks = 4 + (3 if logging == "sync" else 1 if logging == "queue" else 0) + delay
    if ticks > 6:
        issues.append("deadline")
    return tuple(issues), ticks

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
cases=(
    (("consumer","off",0,True),((),4)),
    (("both","off",0,True),(("shared-resource",),4)),
    (("trace","off",0,True),(("consumer-missing",),4)),
    (("consumer","sync",0,True),(("inline-logging","deadline"),7)),
    (("consumer","queue",1,True),((),6)),
    (("consumer","queue",2,True),(("deadline",),7)),
    (("consumer","off",0,False),("UNKNOWN",None)),
)
for i,(args,want) in enumerate(cases,1):
    check(audit(*args),want)
    print(i,*want)

owners={"consumer":{"C"},"trace":{"T"},"both":{"C","T"},"empty":set()}
work={"off":"","queue":"q","sync":"lll"}
count=0
for p,l,d,e in product(owners,work,range(4),(True,False)):
    line="cccc"+work[l]+"w"*d
    bag=[]
    if len(owners[p])>1: bag.append("shared-resource")
    if "C" not in owners[p]: bag.append("consumer-missing")
    if "l" in line: bag.append("inline-logging")
    if line[6:]: bag.append("deadline")
    check(audit(p,l,d,e),(tuple(bag),len(line)) if e else ("UNKNOWN",None))
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
