"""Synthetic periodic paper slips. No signals, files, buses, or instruments."""
from itertools import product
from collections import Counter

KINDS=("clear","contact-only","collector-only","both")
BITS=(False,True,None)

def classify(observed, contact, collector):
    if observed is True:
        allowed={0}
    elif observed is False:
        allowed={1,2,3}
    else:
        allowed=set(range(4))
    if contact is True:
        allowed&={0,2}
    elif contact is False:
        allowed&={1,3}
    if collector is True:
        allowed&={0,1}
    elif collector is False:
        allowed&={2,3}
    return tuple(KINDS[i] for i in sorted(allowed))

def reference(observed, contact, collector):
    result=[]
    for a,b in ((True,True),(False,True),(True,False),(False,False)):
        prediction=(a and b,a,b)
        if all(w is None or v is w for v,w in zip(prediction,(observed,contact,collector))):
            description=("contact" if not a else "", "collector" if not b else "")
            words=[word for word in description if word]
            result.append("both" if len(words)==2 else words[0]+"-only" if words else "clear")
    return tuple(result)

def phase_scan(rows,period):
    result=[]
    for phase in range(period):
        bits=[rows[i] for i in range(phase,len(rows),period)]
        result.append((len(bits),sum(x is True for x in bits),
                       sum(x is False for x in bits),sum(x is None for x in bits)))
    return tuple(result)

def phase_reference(rows,period):
    c=Counter((i%period,bit) for i,bit in enumerate(rows))
    return tuple((sum(c[p,b] for b in (True,False,None)),c[p,True],c[p,False],c[p,None])
                 for p in range(period))

def need(flag,case):
    if not flag:
        raise RuntimeError(case)

def main():
    anchors=(
        ((True,None,None),("clear",)),
        ((False,None,None),("contact-only","collector-only","both")),
        ((False,True,None),("collector-only",)),
        ((False,None,True),("contact-only",)),
        ((True,False,None),()),
        ((False,True,True),()),
        ((None,False,False),("both",)),
        ((None,None,None),KINDS),
    )
    for triple,expected in anchors:
        need(classify(*triple)==reference(*triple)==expected,("anchor",triple))
    for triple in product(BITS,repeat=3):
        need(classify(*triple)==reference(*triple),("truth",triple))
    n=0
    for size in range(7):
        for rows in product(BITS,repeat=size):
            for period in range(1,5):
                got=phase_scan(rows,period)
                need(got==phase_reference(rows,period),("phase",rows,period))
                need(all(a==b+c+d for a,b,c,d in got),("sum",got))
                n+=1
    contact=tuple(i%3!=1 for i in range(12))
    collector=(True,)*12
    world_a=tuple(a and b for a,b in zip(contact,collector))
    world_b=tuple(a and b for a,b in zip(collector,contact))
    need(world_a==world_b, "indistinguishable")
    a=classify(False,False,True)
    b=classify(False,True,False)
    need(a==("contact-only",) and b==("collector-only",),"independent witness")
    expected=((4,4,0,0),(4,0,4,0),(4,4,0,0))
    need(phase_scan(world_a,3)==phase_reference(world_b,3)==expected,"phase hand")
    print(f"anchors={len(anchors)+1} truths=27 phase_cases={n} hardware=not-run")
    print("same phase",expected,"two worlds",a,b)
if __name__ == "__main__":
    main()
