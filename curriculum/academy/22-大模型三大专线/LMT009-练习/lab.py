"""Exact arithmetic on two intentionally artificial, byte-reversible tokenizers."""
from fractions import Fraction as F
import json

def encode(text,group):
    data=text.encode("utf-8")
    if group<1: raise ValueError("positive group")
    return [data[i:i+group] for i in range(0,len(data),group)]

def report(text,group):
    tokens=encode(text,group)
    # Binary toy code with probability 2**(-8) per byte, no EOS.
    bits=sum(8*len(t) for t in tokens); n=len(tokens); size=len(text.encode())
    return dict(bytes=size,tokens=n,bits=bits,
                bits_per_token=str(F(bits,n)) if n else None,
                bits_per_byte=str(F(bits,size)) if size else None)

def aggregate(rows,unit):
    if unit not in {"bytes","tokens"}: raise ValueError(unit)
    n=sum(r[unit] for r in rows)
    return F(sum(r["bits"] for r in rows),n) if n else None

if __name__=="__main__":
    print(json.dumps({x:{str(g):report(x,g) for g in (1,3)} for x in ("小鸭","A鸭🦆","")},ensure_ascii=False,indent=2))
