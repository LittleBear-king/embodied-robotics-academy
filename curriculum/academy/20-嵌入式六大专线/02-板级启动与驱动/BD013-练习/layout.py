"""Exact range checks for a paper memory map. No image I/O."""
from dataclasses import dataclass
from itertools import combinations

LIMIT=128
RAM={"early":((64,80),), "late":((64,80),(84,96))}
FLASH=(0,32)

@dataclass(frozen=True)
class Segment:
    name: str
    phase: str
    kind: str
    run: int
    mem: int
    load: int | None
    disk: int

def contained(base,size,lo,hi):
    return (type(base) is int and type(size) is int and
            0<=lo<=hi<=LIMIT and lo<=base<hi and 0<size<=hi-base)

def inspect(rows):
    good=[]
    problems=[]
    names=set()
    for r in rows:
        if not r.name or r.name in names or r.phase not in RAM:
            raise ValueError("invalid identity or phase")
        names.add(r.name)
        shape=(type(r.mem) is int and r.mem>0 and type(r.disk) is int and
               ((r.kind=="resident" and type(r.load) is int and r.load==r.run and r.disk==r.mem)
                or (r.kind=="zero" and r.load is None and r.disk==0)
                or (r.kind=="copy" and type(r.load) is int and 0<r.disk<=r.mem)))
        if not shape:
            problems.append(r.name+":shape")
            continue
        regions=(FLASH,) if r.kind=="resident" else RAM[r.phase]
        if not any(contained(r.run,r.mem,*area) for area in regions):
            problems.append(r.name+":run")
        elif r.kind=="copy" and not contained(r.load,r.disk,*FLASH):
            problems.append(r.name+":load")
        else:
            good.append(r)
    for a,b in combinations(good,2):
        if a.phase==b.phase and max(a.run,b.run)<min(a.run+a.mem,b.run+b.mem):
            problems.append("+".join(sorted((a.name,b.name)))+":overlap")
    return tuple(sorted(problems))
