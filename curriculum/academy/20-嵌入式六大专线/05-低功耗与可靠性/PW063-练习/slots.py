"""Synthetic card specimens only; no persistence, I/O, or actual recovery."""
from hashlib import sha256
from itertools import product

ERA = "scene-a"
SCHEMA = "card-v1"
MOD = 8
PIGMENTS = ("blue", "green")

def digest(raw):
    return sha256(raw).hexdigest()

def specimen(g, color, era=ERA, schema=SCHEMA, seal="yes", wrong=False):
    raw = f"{era}|{schema}|{g}|{color}|{seal}".encode("ascii")
    return raw, ("!" if wrong else digest(raw))

def inspect(slot):
    if slot is None:
        return "absent", None
    raw, checksum = slot
    if digest(raw) != checksum:
        return "digest", None
    era, schema, g, color, seal = raw.decode("ascii").split("|")
    if era != ERA or schema != SCHEMA:
        return "identity", None
    if g not in "01234567" or len(g)!=1 or color not in PIGMENTS:
        return "content", None
    if seal!="yes":
        return "unsealed", None
    return "eligible", (int(g),color)

# A finite whitelist provides a second inspection method for the practice domain.
CATALOG = {
    specimen(g, color, era, schema, seal)[0]:
    ("identity", None) if era!=ERA or schema!=SCHEMA else
    ("content", None) if g not in range(MOD) or color not in PIGMENTS else
    ("unsealed", None) if seal!="yes" else ("eligible", (g,color))
    for g,color,era,schema,seal in product(
        range(MOD+1), (*PIGMENTS,"pink"), (ERA,"scene-b"), (SCHEMA,"card-v2"), ("yes","no"))
}

def decoded(slot):
    if slot is None:
        return "absent", None
    raw, checksum = slot
    return CATALOG[raw] if checksum == digest(raw) else ("digest", None)

def choose(a,b):
    (sa,x),(sb,y)=inspect(a),inspect(b)
    if x is None or y is None:
        return (sa,sb,"none" if x is y is None else "A" if y is None else "B", x or y)
    delta=(y[0]-x[0])%MOD
    if delta==0:
        return sa,sb,"same" if x==y else "conflict",x if x==y else None
    if delta==MOD//2:
        return sa,sb,"ambiguous",None
    return (sa,sb,"B",y) if delta<MOD//2 else (sa,sb,"A",x)

def reference(a,b):
    (sa,x),(sb,y)=decoded(a),decoded(b)
    available={label:val for label,val in (("A",x),("B",y)) if val is not None}
    if len(available)<2:
        return (sa,sb,*next(iter(available.items()),("none",None)))
    if x[0]==y[0]:
        return (sa,sb,"same",x) if x[1]==y[1] else (sa,sb,"conflict",None)
    for label,(start,_),other in (("B",x,y),("A",y,x)):
        ring=list(range(MOD))
        at=ring.index(start)
        extension=ring[at+1:]+ring[:at+1]
        if other[0] in extension[:3]:
            return sa,sb,label,other
    return sa,sb,"ambiguous",None

def need(flag, case):
    if not flag:
        raise RuntimeError(case)

def main():
    a,b=specimen(7,"blue"),specimen(0,"green")
    anchors=(
        (None,None,("absent","absent","none",None)),
        (a,None,("eligible","absent","A",(7,"blue"))),
        (a,b,("eligible","eligible","B",(0,"green"))),
        (b,a,("eligible","eligible","A",(0,"green"))),
        (a,a,("eligible","eligible","same",(7,"blue"))),
        (b,specimen(0,"blue"),("eligible","eligible","conflict",None)),
        (b,specimen(4,"blue"),("eligible","eligible","ambiguous",None)),
        (a,specimen(0,"green",wrong=True),("eligible","digest","A",(7,"blue"))),
        (a,specimen(0,"green",seal="no"),("eligible","unsealed","A",(7,"blue"))),
        (a,specimen(0,"green",era="scene-b"),("eligible","identity","A",(7,"blue"))),
    )
    for x,y,answer in anchors:
        need(choose(x,y)==reference(x,y)==answer,(x,y,answer))
    pool=[None]
    for raw in CATALOG:
        pool.extend(((raw,digest(raw)),(raw,"!")))
    count=0
    for x,y in product(pool,repeat=2):
        need(choose(x,y)==reference(x,y),(x,y))
        count+=1
    print(f"anchors={len(anchors)} pairs={count} media=not-run")
    print("wrap",choose(a,b),"half-ring",choose(b,specimen(4,"blue")))
if __name__ == "__main__":
    main()
