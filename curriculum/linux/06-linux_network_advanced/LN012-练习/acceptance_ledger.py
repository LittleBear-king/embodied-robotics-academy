from itertools import product

def run(cap, actions):
    available=cap
    submitted=read=0
    left=[]
    right=[]
    for tick,(ask,take) in enumerate(actions):
        if ask is not None:
            got=min(available,ask)
            left.append((tick,submitted,ask,got))
            submitted+=got
            available-=got
        if take is not None:
            received=min(cap-available,take)
            right.append((tick,read,received))
            read+=received
            available+=received
    return left,right,(submitted,read,cap-available)

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    fixture=((5,None),(3,2),(3,1),(2,4),(None,3))
    left,right,end=run(3,fixture)
    eq(left,[(0,0,5,3),(1,3,3,0),(2,3,3,2),(3,5,2,1)])
    eq(right,[(1,0,2),(2,2,1),(3,3,3),(4,6,0)])
    eq(end,(6,6,0))
    eq(run(3,((5,None),))[-1],(3,0,3))
    eq(run(0,((2,1),)),([(0,0,2,0)],[(0,0,0)],(0,0,0)))
    eq(run(2,((2,2),)),([(0,0,2,2)],[(0,0,2)],(2,2,0)))
    eq(run(2,((None,1),))[0],[])
    eq(run(2,((2,None),))[1],[])
    eq(run(2,()),([],[],(0,0,0)))
    n=0
    pair=tuple(product((None,1,3),repeat=2))
    for cap,actions in product(range(4),product(pair,repeat=4)):
        q=[]; offset=consumed=0; left=[]; right=[]
        for t,(ask,take) in enumerate(actions):
            if ask is not None:
                q0=len(q)
                for _ in range(ask):
                    if len(q)==cap:
                        break
                    q.append(offset+len(q)-q0)
                got=len(q)-q0
                left.append((t,offset,ask,got))
                offset+=got
            if take is not None:
                batch=q[:take]
                need=tuple(range(consumed,consumed+len(batch)))
                eq(tuple(batch),need)
                q=q[take:]
                right.append((t,consumed,len(batch)))
                consumed+=len(batch)
        eq(run(cap,actions),(left,right,(offset,consumed,len(q))))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 9 fixed checks; {n} independent ordinal-list contrasts")
    print("Left accepted 3/0/2/1; right consumed 2/1/3/0; accepted prefix, read offsets and business evidence are distinct.")
if __name__=="__main__":
    main()
