from itertools import product

def simulate(cap, rows):
    q=[]
    left=[]
    right=[]
    depth=[]
    for tick,(offer,read) in enumerate(rows):
        if offer is not None:
            if len(q)<cap:
                q.append(offer)
                left.append((tick,offer,"accepted"))
            else:
                left.append((tick,offer,"not_accepted"))
        if read:
            right.append((tick,q.pop(0) if q else None))
        depth.append(len(q))
    return tuple(left),tuple(right),tuple(depth),tuple(q)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    base=((0,False),(1,False),(2,True),(None,True),(None,True))
    a,b,d,q=simulate(2,base)
    eq(a,((0,0,"accepted"),(1,1,"accepted"),(2,2,"not_accepted")))
    eq(b,((2,0),(3,1),(4,None)))
    eq(d,(1,2,1,0,0))
    eq(q,())
    eq(simulate(1,((0,True),)),(((0,0,"accepted"),),((0,0),),(0,),()))
    eq(simulate(1,((0,False),))[3],(0,))
    eq(simulate(0,((0,True),))[0],((0,0,"not_accepted"),))
    eq(simulate(2,((None,True),))[1],((0,None),))
    eq(simulate(2,())[2],())
    eq(simulate(2,((0,False),(1,False)))[1],())
    n=0
    for cap,actions in product(range(4),product(range(4),repeat=6)):
        rows=[(i if action&1 else None,bool(action&2)) for i,action in enumerate(actions)]
        sent={}
        received={}
        snapshots=[]
        for i,(offer,read) in enumerate(rows):
            open_ids=set(sent)-set(received)
            if offer is not None and len(open_ids)<cap:
                sent[offer]=i
                open_ids.add(offer)
            if read and open_ids:
                received[min(open_ids)]=i
                open_ids.remove(min(open_ids))
            snapshots.append(tuple(sorted(open_ids)))
        expect_left=tuple((i,o,"accepted" if o in sent else "not_accepted") for i,(o,_) in enumerate(rows) if o is not None)
        read_inverse={t:k for k,t in received.items()}
        expect_right=tuple((i,read_inverse.get(i)) for i,(_,r) in enumerate(rows) if r)
        eq(simulate(cap,rows),(expect_left,expect_right,tuple(map(len,snapshots)),snapshots[-1]))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 10 fixed checks; {n} independent event-set contrasts")
    print("Capacity 2: accepted 0/1, rejected 2 before read; right reads 0/1/empty; depths 1/2/1/0/0.")

if __name__=="__main__":
    main()
