"""Invented two-byte course record; not a vendor protocol or device command."""
import json
from fractions import Fraction as F

def raw_count(data):
    if len(data)!=2:
        raise ValueError("record length")
    n=int.from_bytes(data,"little")
    if n>1023:
        raise ValueError("synthetic count range")
    return n

def represent(count):
    if type(count) is not int or not 0<=count<=1023:
        raise ValueError("synthetic count range")
    degrees=(F(512)-count)/4  # fictional mounting sign and scale, degrees only in the toy.
    return {"encoded":count.to_bytes(2,"little").hex(),"count":count,"angle":str(degrees),
            "mechanical_class":"within_fixture" if -3<=degrees<=2 else "outside_fixture"}

def from_angle(value):
    count=512-4*F(value)
    if count.denominator!=1:
        raise ValueError("not exactly representable")
    return represent(int(count))

def report(data):
    return represent(raw_count(data))

if __name__=="__main__":
    print(json.dumps([report(bytes.fromhex(s)) for s in ("0002","f801","0402","1002")],
                     indent=2,sort_keys=True))
