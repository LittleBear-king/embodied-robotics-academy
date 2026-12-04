from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product

@dataclass(frozen=True)
class Snapshot:
    key: tuple
    tick_ms: int
    octets: int
    packets: int

def rate(first,last):
    if first.key!=last.key:
        return "SCOPE",None
    dt=last.tick_ms-first.tick_ms
    if dt<=0:
        return "INVALID_WINDOW",None
    b=last.octets-first.octets
    p=last.packets-first.packets
    if min(b,p)<0:
        return "DISCONTINUITY",None
    if p==0 and b:
        return "INCONSISTENT",None
    return "OK",(F(8000*b,dt),F(1000*p,dt),F(b,p) if p else None)

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    x=Snapshot(("desk","rx",3,"synthetic-octets"),100,40000,500)
    y=replace(x,tick_ms=350,octets=46000,packets=580)
    check(rate(x,y),("OK",(192000,320,75)))
    check(rate(x,replace(y,packets=520)),("OK",(192000,80,300)))
    check(rate(x,replace(y,octets=64000)),("OK",(768000,320,300)))
    check(rate(x,replace(y,packets=500)),("INCONSISTENT",None))
    check(rate(x,replace(y,octets=40000,packets=500)),("OK",(0,0,None)))
    check(rate(x,replace(y,key=("desk","tx",3,"synthetic-octets"))),("SCOPE",None))
    check(rate(x,replace(y,key=("desk","rx",4,"synthetic-octets"))),("SCOPE",None))
    check(rate(x,replace(y,tick_ms=100)),("INVALID_WINDOW",None))
    check(rate(x,replace(y,tick_ms=99)),("INVALID_WINDOW",None))
    check(rate(x,replace(y,octets=100)),("DISCONTINUITY",None))
    check(rate(x,replace(y,packets=1)),("DISCONTINUITY",None))
    check(rate(x,replace(y,octets=40001,packets=503,tick_ms=107)),
          ("OK",(F(8000,7),F(3000,7),F(1,3))))
    n=0
    for sizes in product(range(1,7),repeat=3):
        bits=[0 for size in sizes for _ in range(size) for _ in range(8)]
        for duration in range(1,13):
            a=replace(x,tick_ms=0)
            b=replace(x,tick_ms=duration,octets=x.octets+len(bits)//8,packets=x.packets+len(sizes))
            expected=(F(len(bits),1)/F(duration,1000),
                      F(len(sizes),1)/F(duration,1000),
                      sum(F(s,len(sizes)) for s in sizes))
            check(rate(a,b),("OK",expected))
            n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent bit-list contrasts")
    print("6000 octets/250 ms: 192000 bit/s at 80 or 320 packet/s; fixed 320 packet/s allows 192000 or 768000 bit/s.")

if __name__=="__main__":
    main()
