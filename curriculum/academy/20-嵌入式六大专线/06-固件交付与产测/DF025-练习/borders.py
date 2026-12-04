"""Audit a fictitious boundary graph, without touching any flash or real system."""
from itertools import product

def audit(lo,hi,records,complete):
    if not complete:
        return "UNKNOWN",()
    if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=16:
        return "INVALID",()
    if any(lo0<0 or hi0>16 or lo0>=hi0 for _,lo0,hi0 in records):
        return "INVALID",()
    start=(lo//4)*4
    end=((hi-1)//4+1)*4
    touch=tuple(name for name,a,b in records if max(a,start)<min(b,end))
    protected=tuple(name for name in touch if name!="code")
    return ("COLLATERAL" if protected else "CODE_ONLY_SCOPE"),touch

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
LAYOUT=(("code",0,6),("config",6,8),("calibration",8,12),("reserved",12,16))
alt=(("code",0,6),("calibration",6,8),("config",8,12),("reserved",12,16))
fixed=(
    ((0,4,LAYOUT,True),("CODE_ONLY_SCOPE",("code",))),
    ((4,6,LAYOUT,True),("COLLATERAL",("code","config"))),
    ((4,6,alt,True),("COLLATERAL",("code","calibration"))),
    ((7,9,LAYOUT,True),("COLLATERAL",("code","config","calibration"))),
    ((11,13,LAYOUT,True),("COLLATERAL",("calibration","reserved"))),
    ((4,6,LAYOUT,False),("UNKNOWN",())),
    ((6,6,LAYOUT,True),("INVALID",())),
    ((15,17,LAYOUT,True),("INVALID",())),
)
for i,(args,want) in enumerate(fixed,1):
    check(audit(*args),want)
    print(i,*want)

count=0
for a,b,layout,c in product(range(16),range(1,17),(LAYOUT,alt),(True,False)):
    if a>=b:
        continue
    pages=({0,1,2,3},{4,5,6,7},{8,9,10,11},{12,13,14,15})
    occupied=set(range(a,b))
    nearby=set.union(*(page for page in pages if occupied & page))
    hit=tuple(n for n,l,r in layout if nearby & set(range(l,r)))
    truth=("UNKNOWN",()) if not c else (
        ("COLLATERAL" if set(hit)-{"code"} else "CODE_ONLY_SCOPE"),hit)
    check(audit(a,b,layout,c),truth)
    count+=1
print(f"PASS {len(fixed)} fixed, {count} independent")
