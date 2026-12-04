from itertools import product

ROLES=("issue","accept","execute","effect")
SOURCES=("host","inbox","driver","witness")

def audit(records, key, cutoff):
    found={}
    conflict=False
    for k, role, src, span in records:
        if k!=key or role not in ROLES or SOURCES[ROLES.index(role)]!=src:
            continue
        if span[0]>span[1] or role in found and found[role]!=span:
            conflict=True
        found[role]=span
    if conflict:
        return ("CONFLICT",0)
    spans=[]
    for role in ROLES:
        if role not in found:
            break
        spans.append(found[role])
    if not spans:
        return ("UNKNOWN",0)
    earliest=spans[0][0]
    for lo,hi in spans:
        earliest=max(lo,earliest)
        if earliest>hi:
            return ("CONFLICT",0)
    if len(spans)<4:
        return ("UNKNOWN",len(spans))
    if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        return ("ORDER_UNPROVEN",4)
    lo,hi=spans[-1]
    return ("ON_TIME" if hi<=cutoff else "LATE" if lo>cutoff else "CUTOFF_UNPROVEN",4)

def eq(x,y):
    if x!=y:
        raise AssertionError((x,y))

def main():
    key=("lesson",3,8,2)
    rows=[(key,r,s,t) for r,s,t in zip(ROLES,SOURCES,((0,1),(2,3),(5,6),(8,9)))]
    eq(audit(rows,key,9),("ON_TIME",4))
    eq(audit(rows,key,8),("CUTOFF_UNPROVEN",4))
    eq(audit(rows,key,7),("LATE",4))
    eq(audit(rows[:2],key,9),("UNKNOWN",2))
    eq(audit(rows[:2]+rows[3:],key,9),("UNKNOWN",2))
    eq(audit(rows[::-1],key,9),("ON_TIME",4))
    eq(audit(rows+[rows[1]],key,9),("ON_TIME",4))
    eq(audit(rows+[(key,"accept","inbox",(3,4))],key,9),("CONFLICT",0))
    eq(audit(rows[:2]+[(key,"execute","inbox",(5,6))]+rows[3:],key,9),("UNKNOWN",2))
    eq(audit(rows[:2]+[(("lesson",2,8,2),"execute","driver",(5,6))]+rows[3:],key,9),("UNKNOWN",2))
    eq(audit(rows[:2]+[(key,"execute","driver",(1,2))]+rows[3:],key,9),("ORDER_UNPROVEN",4))
    eq(audit(rows[:2]+[(key,"execute","driver",(0,1))]+rows[3:],key,9),("CONFLICT",0))
    eq(audit(rows[:2]+[(key,"execute","driver",(3,4))]+rows[3:],key,9),("ON_TIME",4))
    options=[(a,b) for a in range(4) for b in range(a,4)]
    n=0
    for spans in product(options,repeat=4):
        choices=list(product(*(range(a,b+1) for a,b in spans)))
        valid=[x for x in choices if list(x)==sorted(x)]
        for cutoff in (1,2,3):
            want="CONFLICT" if not valid else "ORDER_UNPROVEN" if len(valid)<len(choices) else (
                "ON_TIME" if all(x[-1]<=cutoff for x in valid) else "LATE" if all(x[-1]>cutoff for x in valid) else "CUTOFF_UNPROVEN")
            eq(audit([(key,r,s,t) for r,s,t in zip(ROLES,SOURCES,spans)],key,cutoff)[0],want)
            n+=1
    print(f"SYNTHETIC ONLY PASS: 13 fixed checks; {n} independent timeline contrasts")
    print("issue 0..1 / accept 2..3 / execute 5..6 / independent effect 8..9; cutoff 9 on time")
    print("Acceptance or wrong generation does not prove execution.")

if __name__=="__main__":
    main()
