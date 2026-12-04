"""Audit artificial byte records only; no external inputs or file modification."""
from itertools import product

BASE=b"ABC12DEF"
LO,HI=3,5

def review(other, layout):
    if layout!="toy-1" or len(other)!=len(BASE):
        return "INCOMPARABLE", ()
    changed=tuple(i for i,(a,b) in enumerate(zip(BASE,other)) if a!=b)
    if any(i<LO or i>=HI for i in changed):
        return "OUTSIDE",changed
    if not other[LO:HI].isdigit():
        return "BAD_FIELD",changed
    return ("ONLY_FIELD" if changed else "SAME"),changed

def check(actual, wanted):
    if actual!=wanted:
        raise AssertionError((actual,wanted))

cases=(
    (BASE,"toy-1",("SAME",())),
    (b"ABC22DEF","toy-1",("ONLY_FIELD",(3,))),
    (b"ABC13DEF","toy-1",("ONLY_FIELD",(4,))),
    (b"ABX12DEF","toy-1",("OUTSIDE",(2,))),
    (b"ABC12XEF","toy-1",("OUTSIDE",(5,))),
    (b"ABCzzDEF","toy-1",("BAD_FIELD",(3,4))),
    (b"ABC13XEF","toy-1",("OUTSIDE",(4,5))),
    (BASE+b"X","toy-1",("INCOMPARABLE",())),
    (BASE,"toy-2",("INCOMPARABLE",())),
)
for i,(record,layout,want) in enumerate(cases,1):
    check(review(record,layout),want)
    print(i,*want)

count=0
for mask in product((False,True),repeat=len(BASE)):
    indices=tuple(i for i,on in enumerate(mask) if on)
    for conforming in (False,True):
        replacements = b"XYZ90UVW" if conforming else b"XYZabUVW"
        data=bytes(replacements[i] if on else c for i,(c,on) in enumerate(zip(BASE,mask)))
        expected=("SAME" if not indices else
                  ("ONLY_FIELD" if conforming else "BAD_FIELD")
                  if set(indices)<= {3,4} else "OUTSIDE")
        check(review(data,"toy-1"),(expected, indices))
        count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
