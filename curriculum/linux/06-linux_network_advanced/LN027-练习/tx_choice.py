"""SYNTHETIC ONLY: no kernel, interface, addresses, clocks or actual hashes."""
from collections import Counter
from itertools import product

CPUS=((0,), (1,), ())
RXQS=((1,), ())
COMP_CPU=(1,0)


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def choose(cached, outstanding, rx, cpu, token):
    if cached is not None and outstanding:
        return cached,"KEEP"
    for options,why in ((RXQS[rx] if rx is not None else (),"RX_ASSOC"),
                        (CPUS[cpu],"CPU_ASSOC")):
        if options:
            return options[token % len(options)],why
    return 0,"DEFAULT"


def oracle(cached,outstanding,rx,cpu,token):
    rows=[(cached is not None and outstanding,cached,"KEEP"),
          (rx==0,1,"RX_ASSOC"),(cpu==0,0,"CPU_ASSOC"),
          (cpu==1,1,"CPU_ASSOC"),(True,0,"DEFAULT")]
    return next((q,why) for allowed,q,why in rows if allowed)


EVENTS=(("offer","a",0,0),("offer","a",1,None),("offer","b",0,None),
        ("complete",1,2,None),("offer","a",0,None),("complete",0,1,None),
        ("offer","c",1,1),("complete",0,1,None),("complete",1,1,None))
IRQ=((0,1),(1,1))


def replay(events):
    cache, pending={},[[],[]]
    offered, cleaned=Counter(),Counter()
    rows=[]
    for tick,(op,a,b,c) in enumerate(events):
        if op=="offer":
            flow, cpu, rx=a,b,c
            q,why=choose(cache.get(flow),any(flow in f for f in pending),rx,cpu,0)
            if flow in pending[1-q]:
                raise AssertionError("paper outstanding barrier")
            pending[q].append(flow)
            cache[flow]=q
            offered[cpu]+=1
            row=(tick,op,flow,cpu,q,why)
        else:
            q=a
            if b>len(pending[q]):
                return "NO_COMPLETION_WITNESS"
            done=tuple(pending[q][:b])
            del pending[q][:b]
            cleaned[COMP_CPU[q]]+=len(done)
            row=(tick,op,done,COMP_CPU[q],q,"COMPLETION")
        rows.append((*row,tuple(map(tuple,pending))))
    return rows,dict(offered),dict(cleaned)


def main():
    rows,issued,cleaned=replay(EVENTS)
    fixed=[
        (rows[0][4:6],(1,"RX_ASSOC")), (rows[1][4:6],(1,"KEEP")),
        (rows[2][4:6],(0,"CPU_ASSOC")), (rows[4][4:6],(0,"CPU_ASSOC")),
        (rows[6][4:6],(1,"CPU_ASSOC")), (rows[8][-1],((),())),
        (issued,{0:3,1:2}),(cleaned,{0:3,1:2}),
        (replay((("complete",0,1,None),)),"NO_COMPLETION_WITNESS"),
        (choose(None,False,None,2,0),(0,"DEFAULT")),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for x,o,r,c,p in product((None,0,1),(False,True),(None,0,1),range(3),range(5)):
        check(choose(x,o,r,c,p),oracle(x,o,r,c,p))
        n+=1
    check(n,270)
    print("SYNTHETIC ONLY: IRQ per CPU independent",IRQ)
    print("turn action object/or-result CPU queue reason pending")
    for row in rows:
        print(*row)
    print("request CPU",issued,"completion CPU",cleaned)
    print(f"{len(fixed)} fixed + {n} independent policy contrasts passed")


if __name__=="__main__":
    main()
