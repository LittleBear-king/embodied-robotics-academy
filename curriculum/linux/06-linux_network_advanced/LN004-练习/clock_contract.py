from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product

@dataclass(frozen=True)
class Reading:
    clock:str
    host:str
    epoch:int
    tick:int
    cumulative:int

WANTED={"awake":"mono","including-pause":"boot","raw-study":"raw"}

def assess(a,b,question):
    if (a.clock,a.host,a.epoch)!=(b.clock,b.host,b.epoch):
        return "DOMAIN",None
    if a.clock!=WANTED[question]:
        return "WRONG_SEMANTICS",None
    if b.tick<=a.tick:
        return "NO_POSITIVE_WINDOW",None
    if b.cumulative<a.cumulative:
        return "COUNTER_GAP",None
    return "OK",F(1000*(b.cumulative-a.cumulative),b.tick-a.tick)

def fixture(active,pause,step,octets):
    spans={"mono":sum(active),"boot":sum(active)+pause,
           "raw":sum(active),"wall":sum(active)+pause+step}
    return {c:(Reading(c,"paper",2,200,0),Reading(c,"paper",2,200+t,octets))
            for c,t in spans.items()}

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    f=fixture((200,300),1500,-2500,1000)
    eq(assess(*f["mono"],"awake"),("OK",2000))
    eq(assess(*f["boot"],"including-pause"),("OK",500))
    eq(assess(*f["raw"],"raw-study"),("OK",2000))
    eq(assess(*f["boot"],"awake"),("WRONG_SEMANTICS",None))
    eq(assess(*f["wall"],"awake"),("WRONG_SEMANTICS",None))
    a,b=f["mono"]
    eq(assess(a,replace(b,epoch=3),"awake"),("DOMAIN",None))
    eq(assess(a,replace(b,host="other"),"awake"),("DOMAIN",None))
    eq(assess(a,replace(b,clock="raw"),"awake"),("DOMAIN",None))
    eq(assess(a,replace(b,tick=a.tick),"awake"),("NO_POSITIVE_WINDOW",None))
    eq(assess(a,replace(b,tick=a.tick-1),"awake"),("NO_POSITIVE_WINDOW",None))
    eq(assess(replace(a,cumulative=9999),b,"awake"),("COUNTER_GAP",None))
    eq(assess(a,replace(b,cumulative=0),"awake"),("OK",0))
    n=0
    for x,y,z,v,clock in product(range(5),range(5),range(5),range(5),WANTED):
        f=fixture((x,y),z,-1,v)
        eligible=(1,)*x+(0,)*z+(1,)*y
        span=len([k for k in eligible if k or clock=="including-pause"])
        want=("OK",F(v)/F(span,1000)) if span else ("NO_POSITIVE_WINDOW",None)
        eq(assess(*f[WANTED[clock]],clock),want)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent eligibility contrasts")
    print("1000 octets / active 500 ms -> 2000 B/s; including 1500 ms pause -> 500 B/s; wall step invalid for elapsed contract")

if __name__=="__main__":
    main()
