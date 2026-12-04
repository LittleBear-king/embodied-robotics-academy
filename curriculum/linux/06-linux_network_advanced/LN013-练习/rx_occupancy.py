from itertools import product

def run(cap,cells):
    accepted=read=0
    history=[]
    for tick,(offer,ask) in enumerate(cells):
        depth=accepted-read
        placed=min(cap-depth,offer)
        accepted+=placed
        peak=accepted-read
        taken=min(peak,ask)
        read+=taken
        history.append((tick,depth,offer,placed,offer-placed,peak,ask,taken,accepted-read))
    return tuple(history),(accepted,read,accepted-read)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    s=((3,0),(3,1),(1,2),(0,6))
    a,b=run(5,s),run(6,s)
    eq(a,(((0,0,3,3,0,3,0,0,3),(1,3,3,2,1,5,1,1,4),(2,4,1,1,0,5,2,2,3),(3,3,0,0,0,3,6,3,0)),(6,6,0)))
    eq(b[-1],(7,7,0))
    eq(sum(x[4] for x in a[0]),1)
    eq(sum(x[4] for x in b[0]),0)
    eq(run(0,((3,5),))[-1],(0,0,0))
    eq(run(10,((0,5),))[-1],(0,0,0))
    eq(run(6,((6,0),))[-1],(6,0,6))
    eq(run(5,((0,0),))[0],((0,0,0,0,0,0,0,0,0),))
    eq(run(5,()),((),(0,0,0)))
    n=0
    pairs=tuple(product(range(3),repeat=2))
    for cap,cells in product(range(5),product(pairs,repeat=4)):
        box=[]
        left=right=0
        trace=[]
        for tick,(offer,ask) in enumerate(cells):
            before=len(box)
            put=0
            for ordinal in range(offer):
                if len(box)==cap: break
                box.append((tick,ordinal))
                put+=1
            at_boundary=len(box)
            taken=len(box[:ask])
            box=box[ask:]
            left+=put
            right+=taken
            trace.append((tick,before,offer,put,offer-put,at_boundary,ask,taken,len(box)))
        eq(run(cap,cells),(tuple(trace),(left,right,len(box))))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 9 fixed checks; {n} independent slot-inventory contrasts")
    print("same 7 offered: capacity 5 accepts/reads 6/6, capacity 6 accepts/reads 7/7; both end empty")

if __name__=="__main__":
    main()
