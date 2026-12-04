"""Unaddressed fictitious two-byte worksheet. No real protocol or device I/O."""
from itertools import product
import sys


def fields(data,order):
    word=int.from_bytes(data,order)
    upper=(word>>13)&7
    raw=(word>>4)&511
    tail=word&15
    return upper,raw if raw<256 else raw-512,tail


def independent(data,order):
    byte_bits=[[int(t) for t in f"{octet:08b}"] for octet in data]
    if order=="little":
        byte_bits.reverse()
    bits=byte_bits[0]+byte_bits[1]
    values=[]
    for i,j,signed in ((0,3,False),(3,12,True),(12,16,False)):
        section=bits[i:j]
        n=len(section)
        coeff=[2**p for p in range(n-1,-1,-1)]
        if signed:
            coeff[0]=-coeff[0]
        values.append(sum(a*b for a,b in zip(section,coeff)))
    return tuple(values)


def pack(f,order):
    upper,signed,tail=f
    return ((upper<<13)|((signed%512)<<4)|tail).to_bytes(2,order)


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    fixed=(
      (bytes.fromhex("A6 5D"),"big",(5,101,13)),
      (bytes.fromhex("A6 5D"),"little",(2,-38,6)),
      (bytes.fromhex("10 00"),"big",(0,-256,0)),
      (bytes.fromhex("0F F0"),"big",(0,255,0)),
      (bytes.fromhex("FF FF"),"big",(7,-1,15)),
    )
    for raw,order,want in fixed:
        check(fields(raw,order),want)
        check(independent(raw,order),want)
    for hi,lo,order in product(range(256),range(256),("big","little")):
        raw=bytes((hi,lo))
        f=fields(raw,order)
        check(f,independent(raw,order))
        check(pack(f,order),raw)
    print(f"{len(fixed)} anchors; 131072 independent field/roundtrip pairs")
    if "report" in sys.argv:
        for raw,order,want in fixed:
            print(raw.hex(" "),order,*want)


if __name__=="__main__":
    main()
