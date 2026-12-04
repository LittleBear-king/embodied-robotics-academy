from itertools import combinations, product

# Contract: insertion, completion opportunity, inclusive cutoff; no real operations.
def decision(arrivals,start,cutoff,mode):
    q=list(arrivals)
    C=[]
    for t in range(start,cutoff+1):
        if any(k<=t for k in q):
            C.append((t,"TAKEN",q[0]))
            break
        if mode=="try":
            C.append((t,"NO_PROGRESS",None))
            break
        C.append((t,"PENDING" if t<cutoff else "EXPIRED",None))
    return tuple(C)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    eq(decision((3,),1,4,"wait"),((1,"PENDING",None),(2,"PENDING",None),(3,"TAKEN",3)))
    eq(decision((3,),1,4,"try"),((1,"NO_PROGRESS",None),))
    eq(decision((3,),3,4,"try"),((3,"TAKEN",3),))
    eq(decision((4,),1,4,"wait")[-1],(4,"TAKEN",4))
    eq(decision((5,),1,4,"wait")[-1],(4,"EXPIRED",None))
    eq(decision((),4,4,"wait"),((4,"EXPIRED",None),))
    eq(decision((0,2),3,4,"wait"),((3,"TAKEN",0),))
    eq(decision((4,),1,1,"try"),((1,"NO_PROGRESS",None),))
    eq(decision((1,),1,1,"wait"),((1,"TAKEN",1),))
    sets=[p for count in range(7) for p in combinations(range(6),count)]
    n=0
    for ar,st,end,mode in product(sets,range(6),range(6),("wait","try")):
        if st>end: continue
        legal=[max(st,a) for a in ar if (a<=st if mode=="try" else a<=end)]
        stop=min(legal) if legal else st if mode=="try" else end
        outcome=("TAKEN",min(ar)) if legal else ("NO_PROGRESS",None) if mode=="try" else ("EXPIRED",None)
        want=tuple((t,"PENDING",None) for t in range(st,stop))+((stop,*outcome),)
        eq(decision(ar,st,end,mode),want)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 9 fixed checks; {n} independent endpoint contrasts")
    print("same offer t=3: wait at t=1 survives to t=3; try t=1 has no progress; try t=3 is a new attempt")

if __name__=="__main__":
    main()
