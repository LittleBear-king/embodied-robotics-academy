"""SYNTHETIC ONLY. Prelabelled objects, no hashes, traffic, network or clocks."""
from itertools import product

ARRIVALS = ((0,0,0,1),(1,1,1))
LOCAL = ((0,0,0,0),(1,1,1))
STEER = ((0,1,1,1),(1,0,0))
CAPS=(4,3)
IRQ=(1,1)


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def batch(state, caps, source, targets):
    q=list(state)
    admitted=[0,0]
    missed=[0,0]
    wake=[0,0]
    for target in targets:
        if q[target] == caps[target]:
            missed[target]+=1
        else:
            admitted[target]+=1
            q[target]+=1
            if source!=target:
                wake[target]=1
    return tuple(q),tuple(admitted),tuple(missed),tuple(wake)


def oracle(state,caps,source,targets):
    projected=[list(range(n)) for n in state]
    accepted,missed=[set(),set()],[set(),set()]
    for i,t in enumerate(targets):
        try:
            slot=next(s for s in range(caps[t]) if s not in projected[t])
        except StopIteration:
            missed[t].add(i)
        else:
            projected[t].append(slot)
            accepted[t].add(i)
    return (tuple(map(len,projected)),tuple(map(len,accepted)),tuple(map(len,missed)),
            tuple(int(bool(accepted[t]) and source!=t) for t in range(2)))


def scenario(assignment):
    q=(0,0)
    completed=[0,0]
    lines=[]
    for src, targets in enumerate(assignment):
        check(len(targets),len(ARRIVALS[src]))
        after,ok,no,wake=batch(q,CAPS,src,targets)
        check((after,ok,no,wake),oracle(q,CAPS,src,targets))
        # fixed paper service budget: one per CPU after each source batch
        done=tuple(min(n,1) for n in after)
        q=tuple(n-k for n,k in zip(after,done))
        for i,n in enumerate(done):
            completed[i]+=n
        lines.append((src,targets,ok,no,wake,after,done,q))
    return tuple(lines),tuple(completed)


def main():
    l,lf=scenario(LOCAL)
    s,sf=scenario(STEER)
    fixed=[
        (l[0][2:],((4,0),(0,0),(0,0),(4,0),(1,0),(3,0))),
        (l[1][2:],((0,3),(0,0),(0,0),(3,3),(1,1),(2,2))),
        (s[0][2:],((1,3),(0,0),(0,1),(1,3),(1,1),(0,2))),
        (s[1][2:],((2,1),(0,0),(1,0),(2,3),(1,1),(1,2))),
        (lf,(2,1)),(sf,(2,2)),
        (batch((0,0),CAPS,0,(1,1,1,1)),((0,3),(0,3),(0,1),(0,1))),
        (batch((0,3),CAPS,0,(1,1)),((0,3),(0,0),(0,2),(0,0))),
        (batch((0,0),CAPS,1,(1,1)),((0,2),(0,2),(0,0),(0,0))),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for caps in product(range(4),repeat=2):
        for q in product(*(range(c+1) for c in caps)):
            for src,k in product(range(2),range(5)):
                for dst in product(range(2),repeat=k):
                    got=batch(q,caps,src,dst)
                    check(got,oracle(q,caps,src,dst))
                    after,admit,miss,_=got
                    check(sum(admit)+sum(miss),k)
                    check(sum(after)-sum(q),sum(admit))
                    n+=1
    check(n,6200)
    print("SYNTHETIC ONLY: hardware IRQ",IRQ,"upstream intake",tuple(map(len,ARRIVALS)))
    print("source dest-tags admitted missed wake after-enqueue served remaining")
    for name,(trace,done) in (("local",(l,lf)),("steer",(s,sf))):
        print(name,*trace,sep="\n")
        print("CPU executed",done)
    print(f"{len(fixed)} fixed + {n} independent slot contrasts passed")


if __name__=="__main__":
    main()
