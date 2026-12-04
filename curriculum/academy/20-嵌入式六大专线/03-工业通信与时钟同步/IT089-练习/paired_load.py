from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product

@dataclass(frozen=True)
class Arm:
    key: str
    condition: str
    endpoint: str
    workload: tuple
    state: str
    mode: str
    timing: tuple
    detail: object

def compare(a, b):
    if (a.mode,b.mode) != ("A","B"):
        return "MODE_MISMATCH",None
    if (a.key,a.condition,a.endpoint,a.workload,a.state) != (b.key,b.condition,b.endpoint,b.workload,b.state):
        return "DESIGN_MISMATCH",None
    if len(a.timing) != len(a.workload) or len(b.timing) != len(a.workload):
        return "INVALID_LEDGER",None
    diffs = tuple(y-x if x is not None and y is not None else None
                  for x,y in zip(a.timing,b.timing))
    return ("INCOMPLETE" if None in diffs else "MATCHED"),diffs

def time_vector(base, effects, position, weather):
    return tuple(x+y+position*weather for x,y in zip(base,effects))

def block(order, base, effect, drift):
    n=len(base)
    a=Arm("run","burst","delivery",tuple(range(n)),"clean","A",
          time_vector(base,(0,)*n,order.index("A"),drift),None)
    b=replace(a,mode="B",timing=time_vector(base,effect,order.index("B"),drift),detail=(n,n-1))
    return a,b

def decision(times,limit=9):
    return tuple("UNKNOWN" if x is None else ("LATE" if x>limit else "ON_TIME") for x in times)

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    a,b=block("AB",(3,5,8),(1,1,2),2)
    c,d=block("BA",(3,5,8),(1,1,2),2)
    x=compare(a,b)[1]
    y=compare(c,d)[1]
    check(x,(3,3,4))
    check(y,(-1,-1,0))
    check(tuple(Fraction(u+v,2) for u,v in zip(x,y)),(1,1,2))
    check(decision(a.timing+c.timing).count("LATE"),1)
    check(decision(b.timing+d.timing).count("LATE"),2)
    check(decision((9,10,None)),("ON_TIME","LATE","UNKNOWN"))
    check(compare(a,replace(b,timing=(6,None,12))),("INCOMPLETE",(3,None,4)))
    check(compare(a,replace(b,timing=(6,8))),("INVALID_LEDGER",None))
    check(compare(a,replace(b,workload=(0,1,9))),("DESIGN_MISMATCH",None))
    check(compare(a,replace(b,state="unsettled")),("DESIGN_MISMATCH",None))
    check(compare(a,replace(b,endpoint="log-write")),("DESIGN_MISMATCH",None))
    check(compare(a,replace(b,condition="quiet")),("DESIGN_MISMATCH",None))
    check(compare(a,replace(b,key="other")),("DESIGN_MISMATCH",None))
    check(compare(b,a),("MODE_MISMATCH",None))
    check(compare(a,replace(b,detail=(3,0))),("MATCHED",(3,3,4)))
    n=0
    for base,effect,d1,d2 in product(range(4,10),range(5),range(-2,3),range(-2,3)):
        # Opposite orders: independent expected mean via row-contrast over paired positions.
        ab=compare(*block("AB",(base,),(effect,),d1))[1][0]
        ba=compare(*block("BA",(base,),(effect,),d2))[1][0]
        alt_total=(base+effect+d1)+(base+effect)
        base_total=base+(base+d2)
        check(ab+ba,alt_total-base_total)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 15 fixed checks; {n} independent block contrasts")
    print("AB differences=3,3,4; BA=-1,-1,0; balanced=1,1,2")
    print("Six planned opportunities per mode: actual synthetic A/B late=1/2; log loss is separate")

if __name__=="__main__":
    main()
