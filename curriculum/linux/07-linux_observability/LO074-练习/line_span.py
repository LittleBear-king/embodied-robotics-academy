"""Synthetic timing only; no serial, device or interface operations."""
import argparse
from fractions import Fraction
from itertools import product

# name, local proxy tick, separately witnessed first/last, remote proof
CARDS=(("A",11,(1,21),25),("B",11,(1,25),None),("C",11,None,None))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def frame_bits(data,parity,stop):
    return 1+data+parity+stop


def last_tick(start, number, nbits, gap):
    return start+number*nbits+(number-1)*gap


def verdict(t,due):
    return "unknown" if t is None else ("pass" if t<=due else "late")


def run():
    require(frame_bits(8,0,1)==10 and frame_bits(8,1,1)==11)
    require(last_tick(1,2,10,0)==21 and last_tick(1,2,10,4)==25)
    require(tuple(verdict(w[1] if w else None,22) for _,_,w,_ in CARDS)==("pass","late","unknown"))
    require(tuple(verdict(r,25) for _,_,_,r in CARDS)==("pass","unknown","unknown"))
    require(Fraction(10*1_000_000,115_200)==Fraction(3125,36))
    got=0
    for data,parity,stop,n,gap in product(range(5,9),range(2),(1,2),range(1,5),(0,2,4)):
        frame=("start",)+("data",)*data+("parity",)*parity+("stop",)*stop
        labels=tuple((i,x) for i in range(n) for x in
                     (frame+("idle",)*gap if i<n-1 else frame))
        require(last_tick(1,n,frame_bits(data,parity,stop),gap)-1==len(labels))
        got+=1
    require(got==192)
    return "LO074 offline: local-proxy=11/11/11; line-end=21/25/unknown; line deadline22=pass/late/unknown; peer deadline25=pass/unknown/unknown; grid=192"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
