from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product

@dataclass(frozen=True)
class Row:
    version:str
    epoch:int
    target:str
    field:str
    unit:str
    raw:int

TABLE={
    ("v1","lag","space"):{"mm":F(1),"cm":F(10)},
    ("v2","lag","duration"):{"ms":F(1),"us":F(1,1000)},
}

def validate(r, current=("v2",8,"duration")):
    v,e,t=current
    if (v,e)!=(r.version,r.epoch):
        return "VERSION_SCOPE",None
    if r.target!=t:
        return "TARGET_SCOPE",None
    factors=TABLE.get((r.version,r.field,r.target))
    if factors is None:
        return "UNDEFINED_FIELD",None
    if r.unit not in factors:
        return "UNIT_MISMATCH",None
    if type(r.raw) is not int:
        return "VALUE_TYPE",None
    base=r.raw*factors[r.unit]
    if not F(1)<=base<=F(12):
        return "OUT_OF_RANGE",None
    return "PREVIEW_ONLY",base

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    v=Row("v2",8,"duration","lag","ms",8)
    examples=[
        (v,("PREVIEW_ONLY",8)),
        (replace(v,raw=1),("PREVIEW_ONLY",1)),
        (replace(v,raw=12),("PREVIEW_ONLY",12)),
        (replace(v,raw=13),("OUT_OF_RANGE",None)),
        (replace(v,raw=0),("OUT_OF_RANGE",None)),
        (replace(v,unit="us",raw=8000),("PREVIEW_ONLY",8)),
        (replace(v,unit="us",raw=1001),("PREVIEW_ONLY",F(1001,1000))),
        (replace(v,unit="us",raw=999),("OUT_OF_RANGE",None)),
        (replace(v,unit="us",raw=12001),("OUT_OF_RANGE",None)),
        (replace(v,unit="mm"),("UNIT_MISMATCH",None)),
        (replace(v,unit=""),("UNIT_MISMATCH",None)),
        (replace(v,epoch=7),("VERSION_SCOPE",None)),
        (replace(v,version="v1",target="space",unit="mm"),("VERSION_SCOPE",None)),
        (replace(v,target="space"),("TARGET_SCOPE",None)),
        (replace(v,field="interval"),("UNDEFINED_FIELD",None)),
        (replace(v,raw=True),("VALUE_TYPE",None)),
        (replace(v,raw="8"),("VALUE_TYPE",None)),
    ]
    for data,expected in examples:
        eq(validate(data),expected)
    eq(validate(Row("v1",3,"space","lag","cm",1),("v1",3,"space")),("PREVIEW_ONLY",10))
    n=0
    for ver,ep,target,field,unit,x in product(("v1","v2","v3"),(7,8),("space","duration"),
                    ("lag","moving"),("mm","cm","ms","us",""),(0,1,12,13,999,1000,8000,12000,12001)):
        r=Row(ver,ep,target,field,unit,x)
        # Separate approval set in raw integer units, not using conversion table.
        allowed=(ver,ep,target,field)==("v2",8,"duration","lag") and (
                 unit=="ms" and x in range(1,13) or unit=="us" and x in range(1000,12001))
        got,y=validate(r)
        eq(got=="PREVIEW_ONLY",allowed)
        if got=="PREVIEW_ONLY":
            eq(y*1000, x if unit=="us" else 1000*x)
        else:
            eq(y,None)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 18 fixed checks; {n} independent raw-unit contrasts")
    print("v2 8 ms = 8000 us; v1 8 mm remains inadmissible; preview is not application")

if __name__=="__main__":
    main()
