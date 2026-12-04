from fractions import Fraction as F
from itertools import product

def audit(entries, rows, width_ms, covered=True):
    if type(width_ms) is not int or width_ms<=0 or len(set(entries))!=len(entries):
        return "INVALID",None
    ids=set(entries)
    view={}
    for identity,role in rows:
        if identity not in ids or role not in ("delivered","discarded","pending"):
            return "SCOPE",None
        if identity in view and view[identity]!=role:
            return "CONFLICT",None
        view[identity]=role
    count=tuple(sum(v==x for v in view.values()) for x in ("delivered","discarded","pending"))
    missing=len(entries)-sum(count)
    return ("ACCOUNTED" if not missing and covered else "INCOMPLETE",
            (count+(missing,),F(1000*count[1],width_ms),
             (F(count[1],len(entries)),F(count[1]+missing,len(entries))) if entries and covered else None))

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    entries=("a","b","c","d","e","f")
    ok=(("a","delivered"),("b","delivered"),("c","delivered"),("d","delivered"),("e","pending"))
    eq(audit(entries,ok,250),("INCOMPLETE",((4,0,1,1),0,(0,F(1,6)))))
    eq(audit(entries,ok+(("f","discarded"),),250),("ACCOUNTED",((4,1,1,0),4,(F(1,6),F(1,6)))))
    eq(audit(entries,ok+(("f","delivered"),),250),("ACCOUNTED",((5,0,1,0),0,(0,0))))
    eq(audit(entries,ok+ok,250),audit(entries,ok,250))
    eq(audit(entries,ok+(("e","discarded"),),250),("CONFLICT",None))
    eq(audit(entries,ok+(("g","discarded"),),250),("SCOPE",None))
    eq(audit(entries,ok,0),("INVALID",None))
    eq(audit(entries+("a",),ok,250),("INVALID",None))
    eq(audit(entries,ok,250,False),("INCOMPLETE",((4,0,1,1),0,None)))
    eq(audit((),(),500),("ACCOUNTED",((0,0,0,0),0,None)))
    n=0
    for states in product(range(4),repeat=6):
        names={1:"delivered",2:"discarded",3:"pending"}
        rows=[(i,names[k]) for i,k in enumerate(states) if k]
        base=tuple(states.count(k) for k in (1,2,3,0))
        alternatives={sum(v==2 for v in states)+sum(bits) for bits in product((0,1),repeat=base[3])}
        expected="ACCOUNTED" if base[3]==0 else "INCOMPLETE"
        eq(audit(tuple(range(6)),rows,250),(expected,(base,base[1]*4,
             (F(min(alternatives),6),F(max(alternatives),6)))))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 10 fixed checks; {n} independent disposition assignments")
    print("6 entries: 4 delivered, 1 pending, 1 unknown; discard fraction [0, 1/6], not 2/6.")

if __name__=="__main__":
    main()
