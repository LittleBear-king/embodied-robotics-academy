from itertools import permutations, product

def allocate(cap, demand, reserve):
    req=tuple(demand)+tuple(reserve)
    if any(x<0 for x in (cap,)+req):
        raise ValueError("nonnegative integer ledger only")
    total=sum(req)
    return (total<=cap, cap-total)

def burst(windows, event_cycles, cost):
    counts={t:0 for t in range(len(windows))}
    for t in event_cycles:
        if t not in counts:
            return "OUTSIDE"
        counts[t]+=1
    return "FIT" if all(counts[t]*cost<=windows[t] for t in counts) else "OVER"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    phases = [(3,3,2,0),(3,3,0,2),(3,3,2,0),(3,3,0,2)]
    base = [allocate(12,row,(3,1)) for row in phases]
    check(base,[(True,0)]*4)
    check(allocate(12,(3,3,2,2),(3,1)),(False,-2))
    check(allocate(12,(3,3,2,0),(3,2)),(False,-1))
    check(allocate(12,(2,2,2,0),(3,1)),(True,2))
    check(allocate(12,(2,2,0,0),(3,1)),(True,4))
    check(burst((3,3,3,3),(0,2),2),"FIT")
    check(burst((3,3,3,3),(0,0),2),"OVER")
    check(burst((3,3,3,3),(0,4),2),"OUTSIDE")
    check(burst((3,3,3,3),(),2),"FIT")
    check(burst((3,3,3,3),(1,),3),"FIT")
    check(burst((3,3,3,3),(1,),4),"OVER")
    check(allocate(0,(0,),()),(True,0))
    n=0
    for cap,a,b,c,guard in product(range(9),range(5),range(5),range(5),range(5)):
        # Independent discrete packing witness over every order.
        lengths=(a,b,c,guard)
        witness=False
        for arrangement in permutations(lengths):
            occupied=set()
            for length in arrangement:
                left=len(occupied)
                occupied.update(range(left,left+length))
            witness |= occupied.issubset(range(cap))
        check(allocate(cap,(a,b),(c,guard))[0],witness)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent packing contrasts")
    print("Nominal phased total=12 each / same-phase peak=14 / reduced per-cycle slack=2,4,2,4")
    print("Two 2-slot bursts on different rounds fit; same-round burst exceeds 3-slot reserve")

if __name__=="__main__":
    main()
