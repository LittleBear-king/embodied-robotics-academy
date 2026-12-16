FRAMES = {"F/4": "Frame-Q", "F/8": "Frame-Q"}
PARTS = {"P/17": "Leaf-Z", "P/18": "Leaf-Z", "P/23": "Leaf-Y"}
SOCKETS = {"L", "R"}

# frame, socket, part, inclusive start, exclusive end
MOUNT = [
    ("F/4", "L", "P/17", 0, 5),
    ("F/4", "L", "P/18", 5, 10),
    ("F/4", "R", "P/23", 0, 10),
    ("F/8", "R", "P/17", 5, 10),
]
# scope, alias, frame instance, inclusive start, exclusive end
ALIASES = [
    ("hall-a", "front", "F/4", 0, 10),
    ("hall-b", "front", "F/8", 0, 10),
    ("hall-a", "next", "F/4", 0, 5),
    ("hall-a", "next", "F/8", 5, 10),
]


def touches(a,b):
    return max(a[-2],b[-2]) < min(a[-1],b[-1])


def validate(rows):
    for i,r in enumerate(rows):
        f,s,p,a,b = r
        if f not in FRAMES or s not in SOCKETS or p not in PARTS or not 0 <= a < b <= 10:
            raise ValueError("unknown key or invalid interval")
        for q in rows[:i]:
            if touches(q,r):
                if q[:2] == r[:2]:
                    raise ValueError("simultaneous socket occupancy")
                if q[2] == p:
                    raise ValueError("simultaneous part placement")


def occupant(rows, f, s, t):
    if f not in FRAMES or s not in SOCKETS or not 0 <= t <= 10:
        raise ValueError("unknown query key")
    found = {p for fid,slot,p,a,b in rows if (fid,slot)==(f,s) and a<=t<b}
    if len(found)>1:
        raise ValueError("ambiguous placement")
    return next(iter(found),None)


def resolve(rows, scope, name, t):
    if scope is None:
        raise ValueError("scope required")
    found = {f for k,n,f,a,b in rows if (k,n)==(scope,name) and a<=t<b}
    if len(found)>1:
        raise ValueError("ambiguous alias")
    return next(iter(found),None)


def check(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")


def reject(label, fn, want):
    try:
        fn()
    except ValueError as exc:
        check(label,str(exc),want)
    else:
        raise AssertionError(f"accepted {label}")


def run():
    validate(MOUNT)
    validate(MOUNT[::-1])
    check("same model, different part instances",PARTS["P/17"]==PARTS["P/18"] and "P/17"!="P/18",True)
    check("before replacement",occupant(MOUNT,"F/4","L",4),"P/17")
    check("at exact handoff",occupant(MOUNT,"F/4","L",5),"P/18")
    check("same moved part on another frame",occupant(MOUNT,"F/8","R",5),"P/17")
    check("query outside interval is unknown",occupant(MOUNT,"F/4","L",10),None)
    check("name requires scope", (resolve(ALIASES,"hall-a","front",4),
                                  resolve(ALIASES,"hall-b","front",4)),("F/4","F/8"))
    check("alias reused at boundary",resolve(ALIASES,"hall-a","next",5),"F/8")
    check("point queries robust to order",
          [occupant(MOUNT,"F/4","L",i) for i in range(11)],
          [occupant(MOUNT[::-1],"F/4","L",i) for i in range(11)])
    reject("unscoped alias",lambda: resolve(ALIASES,None,"front",4),"scope required")
    reject("overlapping alias",lambda: resolve(ALIASES+[("hall-a","front","F/8",3,6)],"hall-a","front",5),
           "ambiguous alias")
    reject("overlapping socket",lambda: validate(MOUNT+[("F/4","L","P/23",4,5)]),
           "simultaneous socket occupancy")
    reject("one part in two sockets",lambda: validate(MOUNT+[("F/8","L","P/23",4,5)]),
           "simultaneous part placement")
    reject("model name is not instance",lambda: occupant(MOUNT,"Frame-Q","L",4),"unknown query key")

if __name__ == "__main__":
    run()
