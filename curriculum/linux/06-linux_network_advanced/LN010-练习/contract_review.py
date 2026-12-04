from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product

@dataclass(frozen=True)
class Claim:
    layer: str
    direction: str
    clock: str
    epoch: int
    unit: str
    width: int
    cohort: tuple
    measures: tuple

PLAN=Claim("synthetic-client","rx","awake",5,"octet",250,
           ("a","b","c","d","e","f"),(500,500,500,500,500,500))

def review(row):
    if (row.layer,row.direction,row.clock,row.epoch,row.unit)!=(
        PLAN.layer,PLAN.direction,PLAN.clock,PLAN.epoch,PLAN.unit):
        return "SCOPE",None
    if row.width!=PLAN.width:
        return "WINDOW",None
    if row.cohort!=PLAN.cohort or len(row.measures)!=len(row.cohort):
        return "COHORT",None
    if any(x is None for x in row.measures):
        return "UNKNOWN",None
    if any(type(x) is not int or x<0 for x in row.measures):
        return "INVALID",None
    if not any(row.measures):
        return "BOUNDED",(0,0)
    total=sum(row.measures)
    fixed_width_s=F(row.width,1000)
    count=sum(x>0 for x in row.measures)
    return "BOUNDED",(F(8*total)/fixed_width_s,F(count)/fixed_width_s)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    examples=[
        (PLAN,("BOUNDED",(96000,24))),
        (replace(PLAN,width=500,measures=(1000,)*6),("WINDOW",None)),
        (replace(PLAN,layer="wire-budget"),("SCOPE",None)),
        (replace(PLAN,direction="tx"),("SCOPE",None)),
        (replace(PLAN,clock="boot"),("SCOPE",None)),
        (replace(PLAN,epoch=4),("SCOPE",None)),
        (replace(PLAN,unit="bit"),("SCOPE",None)),
        (replace(PLAN,cohort=PLAN.cohort[:-1]),("COHORT",None)),
        (replace(PLAN,measures=(0,0,0,0,0,0)),("BOUNDED",(0,0))),
        (replace(PLAN,measures=(500,500,None,500,500,500)),("UNKNOWN",None)),
        (replace(PLAN,measures=(-1,1,1,1,1,1)),("INVALID",None)),
        (replace(PLAN,measures=(True,)*6),("INVALID",None)),
    ]
    for r,wanted in examples:
        eq(review(r),wanted)
    n=0
    for values in product(range(4),repeat=6):
        bit_tokens=[0 for x in values for _ in range(x) for _ in range(8)]
        active={k for k,v in zip(PLAN.cohort,values) if v}
        eq(review(replace(PLAN,measures=values)),("BOUNDED",(4*len(bit_tokens),4*len(active))))
        n+=1
    print(f"SYNTHETIC ONLY PASS: {len(examples)} fixed checks; {n} independent token/set contrasts")
    print("3000 octets / 250 ms -> 96000 bit/s, 24 active identities/s. Same nominal bit/s at 6000 octets / 500 ms cannot pass the frozen window.")
if __name__=="__main__":
    main()
