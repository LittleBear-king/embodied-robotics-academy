"""SYNTHETIC ONLY. Paper descriptors, IRQs and CPU accounting."""
from itertools import product

SIZE = (4,4)
ROUTE = {"r0":"cpu0","r1":"cpu1"}
EVENTS = (("r0","offer",2),("r0","offer",2),("r0","offer",1),
          ("r1","offer",3),("r0","irq",1),("r1","irq",1),
          ("r0","poll",1),("r1","poll",1),("r0","offer",1),
          ("r0","poll",2),("r0","irq",1))


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def replay(events):
    queues = {r:[] for r in ROUTE}
    pos = {r:[0,0] for r in ROUTE}
    irq = {cpu:0 for cpu in ROUTE.values()}
    work = {cpu:[0,0,0] for cpu in ROUTE.values()} # calls, objects, descriptors
    rejected = {r:0 for r in ROUTE}
    table = []
    for t,(r,kind,qty) in enumerate(events):
        q, (head,tail), cpu = queues[r],pos[r],ROUTE[r]
        size = SIZE[int(r[1])]
        room = size - (tail-head)
        if kind == "offer":
            if qty <= room:
                q.append(qty)
                tail += qty
            else:
                rejected[r] += 1
        elif kind == "irq":
            irq[cpu] += qty
        elif kind == "poll":
            take = q[:qty]
            del q[:qty]
            released = sum(take)
            head += released
            for field,n in enumerate((1,len(take),released)):
                work[cpu][field] += n
        else:
            raise ValueError(kind)
        check(tail-head,sum(q))
        pos[r] = [head,tail]
        table.append((t,r,kind,qty,head%size,tail%size,tail-head,len(q)))
    return table,irq,work,rejected


def count_ring(h,t,n,amount):
    length = t-h
    if not 0 <= length <= n:
        return "RANGE"
    if amount > n-length:
        return "FULL"
    return (h%n,(t+amount)%n,length+amount)


def slots(h,t,n,amount):
    live = {x%n for x in range(h,t)}
    new = {(t+x)%n for x in range(amount)}
    if len(new) != amount or live & new:
        return "FULL"
    return h%n,(t+amount)%n,len(live|new)


def delta(before,after):
    # source, ring/CPU scope, map generation, meaning, cut, count
    if before[:4] != after[:4]:
        return "IDENTITY"
    if before[4] >= after[4]:
        return "CUT"
    if after[5] < before[5]:
        return "COUNTER_DISCONTINUITY"
    return after[5]-before[5]


def main():
    table,irq,work,rejected=replay(EVENTS)
    source = ("paper","cpu0",1,"irq",0,10)
    fixed = [
        (table[1][-4:],(0,0,4,2)),(table[2][-2:],(4,2)),
        (table[6][-4:],(2,0,2,1)),(table[7][-4:],(3,3,0,0)),
        (table[8][-4:],(2,1,3,2)),(table[9][-4:],(1,1,0,0)),
        (irq,{"cpu0":2,"cpu1":1}), (work,{"cpu0":[2,3,5],"cpu1":[1,1,3]}),
        (rejected,{"r0":1,"r1":0}),
        (delta(source,("paper","cpu0",1,"irq",10,12)),2),
        (delta(source,("paper","cpu1",1,"irq",10,12)),"IDENTITY"),
        (delta(source,("paper","cpu0",2,"irq",10,12)),"IDENTITY"),
        (delta(source,("paper","cpu0",1,"poll",10,12)),"IDENTITY"),
        (delta(source,("paper","cpu0",1,"irq",0,12)),"CUT"),
        (delta(source,("paper","cpu0",1,"irq",10,9)),"COUNTER_DISCONTINUITY"),
        (count_ring(3,8,4,1),"RANGE"),
    ]
    for g,w in fixed:
        check(g,w)
    n=0
    for size in range(1,8):
        for h,length,amount in product(range(16),range(size+1),range(size+2)):
            check(count_ring(h,h+length,size,amount),slots(h,h+length,size,amount))
            n+=1
    check(n,3808)
    print("SYNTHETIC ONLY: tick ring event amount hmod tmod slots objects")
    for row in table:
        print(*row)
    print("IRQ delivered",irq)
    print("CPU calls objects descriptors",work)
    print("ring refused objects",rejected)
    print(f"{len(fixed)} fixed + {n} independent ring slot contrasts passed")


if __name__ == "__main__":
    main()
