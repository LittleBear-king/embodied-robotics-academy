"""Classify paper boot records. No machine resets, access, images, or I/O."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Record:
    epoch:int=2
    flags:tuple=("timer",)
    phase:str="before-ready"
    alternate:str="verified"
    readable:str="verified"
    bounded:bool=True

def report(r):
    if r.epoch != 2:
        return "STALE", "UNKNOWN_SCOPE"
    if r.phase!="before-ready":
        return "UNLOCATED", "UNKNOWN_SCOPE"
    source = ("UNKNOWN" if not r.flags else
              r.flags[0] if len(r.flags)==1 else "AMBIGUOUS")
    if r.alternate=="absent" or r.readable=="incompatible" or not r.bounded:
        status="NO_DECLARED_PATH"
    elif r.alternate!="verified" or r.readable!="verified":
        status="PENDING"
    else:
        status="PAPER_RECOVERABLE"
    return source,status

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
base=Record()
cases=(
    (base,("timer","PAPER_RECOVERABLE")),
    (replace(base,flags=("supply",)),("supply","PAPER_RECOVERABLE")),
    (replace(base,flags=()),("UNKNOWN","PAPER_RECOVERABLE")),
    (replace(base,flags=("timer","supply")),("AMBIGUOUS","PAPER_RECOVERABLE")),
    (replace(base,alternate="absent"),("timer","NO_DECLARED_PATH")),
    (replace(base,readable="incompatible"),("timer","NO_DECLARED_PATH")),
    (replace(base,readable="unknown"),("timer","PENDING")),
    (replace(base,bounded=False),("timer","NO_DECLARED_PATH")),
    (replace(base,epoch=1),("STALE","UNKNOWN_SCOPE")),
    (replace(base,phase="unlocated"),("UNLOCATED","UNKNOWN_SCOPE")),
)
for i,(row,want) in enumerate(cases,1):
    check(report(row),want)
    print(i,*want)

classes={
    (): "UNKNOWN", ("timer",): "timer", ("supply",): "supply",
    ("timer","supply"): "AMBIGUOUS"}
count=0
for epoch,flags,phase,a,b,t in product(
  (1,2),classes,("before-ready","unlocated"),
  ("verified","absent","unknown"),("verified","incompatible","unknown"),(False,True)):
    table={
        0:(epoch!=2,("STALE","UNKNOWN_SCOPE")),
        1:(phase!="before-ready",("UNLOCATED","UNKNOWN_SCOPE")),
        2:((a,b,t) not in {(x,y,True) for x in ("verified","unknown")
                            for y in ("verified","unknown")},(classes[flags],"NO_DECLARED_PATH")),
        3:(a=="unknown" or b=="unknown",(classes[flags],"PENDING")),
        4:(True,(classes[flags],"PAPER_RECOVERABLE"))
    }
    want=next(value for usable,value in table.values() if usable)
    check(report(Record(epoch,flags,phase,a,b,t)),want)
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
