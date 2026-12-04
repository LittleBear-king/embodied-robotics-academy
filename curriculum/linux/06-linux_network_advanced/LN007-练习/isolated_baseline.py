from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product

@dataclass(frozen=True)
class Arm:
    context: tuple
    ops: tuple
    outcomes: tuple
    stage: tuple

def compare(a,b,expected):
    if a.context!=b.context:
        return "CONTEXT_MISMATCH",None
    if a.ops!=b.ops or len(set(a.ops))!=len(a.ops):
        return "OPPORTUNITY_MISMATCH",None
    changed={i for i,(x,y) in enumerate(zip(a.stage,b.stage)) if x!=y}
    if len(a.stage)!=len(b.stage) or changed!=({expected} if expected is not None else set()):
        return "FACTOR_MISMATCH",None
    if len(a.ops)!=len(a.outcomes) or len(b.ops)!=len(b.outcomes):
        return "BAD_LEDGER",None
    if any(x is None or y is None for x,y in zip(a.outcomes,b.outcomes)):
        return "UNKNOWN",None
    n=sum(map(int,b.outcomes))-sum(map(int,a.outcomes))
    return "MATCHED",(n,F(n*1000,a.context[-1]),F(n,len(a.ops)) if a.ops else None)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    a=Arm(("desk","rx",2,"abstract items",250),tuple(range(6)),(1,1,1,1,1,1),(0,0,0))
    b=replace(a,outcomes=(1,1,0,1,0,1),stage=(0,1,0))
    eq(compare(a,b,1),("MATCHED",(-2,-8,F(-1,3))))
    eq(compare(a,a,None),("MATCHED",(0,0,0)))
    eq(compare(a,b,2),("FACTOR_MISMATCH",None))
    eq(compare(a,replace(b,stage=(1,1,0)),1),("FACTOR_MISMATCH",None))
    eq(compare(a,replace(b,stage=(0,0,0)),1),("FACTOR_MISMATCH",None))
    eq(compare(a,replace(b,context=a.context[:-1]+(500,)),1),("CONTEXT_MISMATCH",None))
    eq(compare(a,replace(b,ops=tuple(reversed(a.ops))),1),("OPPORTUNITY_MISMATCH",None))
    eq(compare(a,replace(b,outcomes=(1,1,1)),1),("BAD_LEDGER",None))
    eq(compare(a,replace(b,outcomes=(1,1,None,1,0,1)),1),("UNKNOWN",None))
    eq(compare(a,replace(b,outcomes=a.outcomes),1),("MATCHED",(0,0,0)))
    n=0
    for x,y in product(product((0,1),repeat=6),repeat=2):
        xs={k for k,v in zip(a.ops,x) if v}
        ys={k for k,v in zip(a.ops,y) if v}
        signed=len(ys-xs)-len(xs-ys)
        eq(compare(replace(a,outcomes=x),replace(b,outcomes=y),1),
           ("MATCHED",(signed,4*signed,F(signed,6))))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 10 fixed checks; {n} independent set contrasts")
    print("6 planned entries per 250 ms: baseline 6, sham 6, isolated scenario 4; difference -8 observed items/s; unknown is not zero.")

if __name__=="__main__":
    main()
