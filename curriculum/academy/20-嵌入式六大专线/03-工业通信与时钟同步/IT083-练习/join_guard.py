from itertools import product

KEY=("paper-cell",7,"out","handoff",0)
OTHER=("paper-cell",7,"out","handoff",1)
OLD=("paper-cell",6,"out","handoff",0)


def review(key, rows, cutoff, covered):
    sides={"user":{}, "abstract_bus":{}}
    malformed=set()
    for side, ident, event, t, seen in rows:
        if ident!=key or side not in sides or seen>cutoff:
            continue
        if seen<t:
            malformed.add(side)
        sides[side].setdefault(event,set()).add((t,seen))
    counts=tuple(len(x) for x in sides.values())
    if malformed or any(len(v)>1 for x in sides.values() for v in x.values()):
        return "SOURCE_CONFLICT", counts, None
    if max(counts)>1:
        return "KEY_COLLISION", counts, None
    if counts!=(1,1):
        return ("MISSING_IN_COVERAGE" if covered else "UNKNOWN_COVERAGE"), counts, None
    if not covered:
        return "UNKNOWN_COVERAGE",counts,None
    ids=tuple(next(iter(x)) for x in sides.values())
    a,b=(next(iter(next(iter(x.values()))))[0] for x in sides.values())
    if not 0<=b-a<=4:
        return "TIMING_CONTRADICTION",counts,None
    return "PAIR",counts,ids


def main():
    def u(e="U",t=5,s=6,key=KEY):
        return "user",key,e,t,s
    def b(e="B",t=7,s=8,key=KEY):
        return "abstract_bus",key,e,t,s
    def q(rows,cut=10,covered=True):
        return review(KEY,rows,cut,covered)
    base=[u(),b()]
    cases=[
        (q(base),("PAIR",(1,1),("U","B"))),
        (q(base[::-1]),("PAIR",(1,1),("U","B"))),
        (q(base+base),("PAIR",(1,1),("U","B"))),
        (q(base+[b("B2",8,9)]),("KEY_COLLISION",(1,2),None)),
        (q(base+[b("B2",10,10)]),("KEY_COLLISION",(1,2),None)),
        (q(base+[u("U2",6,7)]),("KEY_COLLISION",(2,1),None)),
        (q(base+[b("B2"),u("U2")]),("KEY_COLLISION",(2,2),None)),
        (q(base+[b(t=8,s=9)]),("SOURCE_CONFLICT",(1,1),None)),
        (q([u(),b(t=9,s=8)]),("SOURCE_CONFLICT",(1,1),None)),
        (q([u(),b(t=5,s=5)]),("PAIR",(1,1),("U","B"))),
        (q([u(),b(t=9,s=10)]),("PAIR",(1,1),("U","B"))),
        (q([u(),b(t=10,s=10)]),("TIMING_CONTRADICTION",(1,1),None)),
        (q([u(),b(t=4,s=5)]),("TIMING_CONTRADICTION",(1,1),None)),
        (q([u(),b(key=OLD)]),("MISSING_IN_COVERAGE",(1,0),None)),
        (q([u(),b(key=OTHER)]),("MISSING_IN_COVERAGE",(1,0),None)),
        (q([u()]),("MISSING_IN_COVERAGE",(1,0),None)),
        (q([u()],covered=False),("UNKNOWN_COVERAGE",(1,0),None)),
        (q(base,covered=False),("UNKNOWN_COVERAGE",(1,1),None)),
        (q(base+[b("B2",8,11)]),("PAIR",(1,1),("U","B"))),
        (q(base+[b("B2",8,11)],cut=11),("KEY_COLLISION",(1,2),None)),
        (q([u(),b(),b(key=OLD)]),("PAIR",(1,1),("U","B"))),
        (q([]),("MISSING_IN_COVERAGE",(0,0),None)),
    ]
    for i,(actual,wanted) in enumerate(cases,1):
        if actual!=wanted:
            raise AssertionError((i,actual,wanted))

    grid=0
    for un,bn,bt,bs,cut,ok,other,repeat in product(
            range(3),range(3),range(4,11),range(4,12),range(7,12),
            (False,True),(False,True),(1,2)):
        us=[u(f"U{i}") for i in range(un)]
        bb=[b(f"B{i}",bt,bs,OLD if other else KEY) for i in range(bn)]
        n=bn if not other and bs<=cut else 0
        cardinality=(un,n)
        if n and (bt,bs) not in {(x,y) for x in range(4,11) for y in range(x,12)}:
            expected="SOURCE_CONFLICT"
        elif cardinality not in ((0,0),(0,1),(1,0),(1,1)):
            expected="KEY_COLLISION"
        elif not ok:
            expected="UNKNOWN_COVERAGE"
        elif cardinality!=(1,1):
            expected="MISSING_IN_COVERAGE"
        else:
            expected="PAIR" if bt in {5,6,7,8,9} else "TIMING_CONTRADICTION"
        wanted=expected,cardinality,("U0","B0") if expected=="PAIR" else None
        got=q((us+bb)*repeat,cut,ok)
        if got!=wanted:
            raise AssertionError((un,bn,bt,bs,cut,ok,other,repeat,got,wanted))
        grid+=1
    print("SYNTHETIC ONLY: fictional userspace and bus labels; no real capture, device or clock")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent pairing contrasts")


if __name__=="__main__":
    main()
