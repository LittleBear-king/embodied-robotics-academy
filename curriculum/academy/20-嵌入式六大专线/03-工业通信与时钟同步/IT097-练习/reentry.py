from itertools import product

KEY=("ref",2,"mapB")
def audit(rows):
    state="UNQUALIFIED"
    streak=0
    seen=None
    output=[]
    for tick,key,event,lower,upper in rows:
        if seen is not None and tick!=seen+1:
            streak=0
            state="UNQUALIFIED"
        seen=tick
        if key!=KEY or event!="LOCK" or lower is None or upper is None or lower>upper:
            streak=0
            state="UNQUALIFIED"
        elif lower < -3 or upper > 3:
            streak=0
            state="UNQUALIFIED"
        else:
            streak+=1
            state="QUALIFIED" if streak>=3 else "COLLECTING"
        output.append(state)
    return tuple(output)

def good(t,key=KEY):
    return (t,key,"LOCK",-3,3)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    base=[good(t) for t in range(8)]
    eq(audit(base[:1]),("COLLECTING",))
    eq(audit(base[:3])[-1],"QUALIFIED")
    eq(audit(base[:2]+[good(3)])[-1],"COLLECTING")
    eq(audit(base[:2]+[good(1)])[-1],"COLLECTING")
    eq(audit(base[:2]+[good(2,("ref",1,"mapA"))])[-1],"UNQUALIFIED")
    eq(audit(base[:2]+[(2,KEY,"LOCK",-3,4)])[-1],"UNQUALIFIED")
    eq(audit(base[:2]+[(2,KEY,"LOCK",None,None)])[-1],"UNQUALIFIED")
    eq(audit(base[:2]+[(2,KEY,"LOSS",-2,2)])[-1],"UNQUALIFIED")
    eq(audit(base[:2]+[(2,KEY,"LOCK",2,-2)])[-1],"UNQUALIFIED")
    eq(audit(base[:3]+[(3,KEY,"LOSS",None,None)]+base[4:7])[-4:],
       ("UNQUALIFIED","COLLECTING","COLLECTING","QUALIFIED"))
    eq(audit(base[:3]+[(3,KEY,"HOLD",-2,2)])[-1],"UNQUALIFIED")
    n=0
    for choices in product(range(6),repeat=6):
        events=[]
        t=0
        expected=[]
        # Golden rule uses presence of all three distinct qualifying slots in a suffix.
        eligible=set()
        for c in choices:
            if c==5:
                t+=1
            row=good(t) if c in (0,5) else (
                (t,KEY,"HOLD",0,0) if c==1 else
                (t,KEY,"LOCK",None,None) if c==2 else
                good(t,("ref",1,"mapA")) if c==3 else (t,KEY,"LOCK",-4,3))
            events.append(row)
            if c in (0,5):
                eligible.add(t)
                expected.append("QUALIFIED" if {t,t-1,t-2}<=eligible else "COLLECTING")
            else:
                expected.append("UNQUALIFIED")
            t+=1
        eq(audit(events),tuple(expected))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 11 fixed checks; {n} independent entry contrasts")
    print("Lock receipt alone collects; three contiguous in-band current-epoch rows qualify; loss revokes.")

if __name__=="__main__":
    main()
