"""SYNTHETIC ONLY: integer placement and tagged accesses, no system I/O."""
from itertools import product
from collections import Counter

IRQ=(2,2)
DEVICE_NODE=0
CPU_NODES=(0,1)
# Access count is a paper weight, not bytes or time.
ACCESSES=(("a",0,3),("b",0,5),("c",1,2),("d",1,4))


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def assess(rows, mem, cpu_nodes=CPU_NODES, device=DEVICE_NODE):
    totals=[0,0,0]
    details=[]
    for key,cpu,n in rows:
        node=cpu_nodes[cpu]
        page=mem.get(key)
        index=2 if page is None or node is None else int(page!=node)
        totals[index]+=n
        details.append((key,cpu,node,page,device,n,("LOCAL","REMOTE","UNKNOWN")[index],
                        "UNKNOWN" if node is None or device is None else
                        "NEAR" if node==device else "FAR"))
    local,remote,unknown=totals
    return tuple(totals),(remote,remote+unknown),details


def oracle(rows,mem,cpu_nodes):
    groups=[set(),set(),set()]
    for key,cpu,n in rows:
        candidates=(0,1) if mem.get(key) is None else (mem[key],)
        nodes=(0,1) if cpu_nodes[cpu] is None else (cpu_nodes[cpu],)
        possibilities={x!=y for x,y in product(candidates,nodes)}
        group=2 if len(possibilities)>1 else int(next(iter(possibilities)))
        groups[group].update((key,i) for i in range(n))
    local,remote,unknown=map(len,groups)
    return (local,remote,unknown),(remote,remote+unknown)


def join(meta,page):
    # identity, generation, coverage cut
    return page[3] if meta==page[:3] else None


def main():
    sa=assess(ACCESSES,{"a":0,"b":1,"c":1,"d":0})
    sb=assess(ACCESSES,{"a":0,"b":0,"c":1,"d":1})
    sc=assess(ACCESSES,{"a":0,"b":1,"c":1})
    fixed=[
        (sa[:2],((5,9,0),(9,9))), (sb[:2],((14,0,0),(0,0))),
        (sc[:2],((5,5,4),(5,9))),
        (sa[2][1][-2:],("REMOTE","NEAR")),
        (sa[2][2][-2:],("LOCAL","FAR")),
        (assess(ACCESSES,{},(None,1))[:2],((0,0,14),(0,14))),
        (join(("d",1,8),("d",1,8,0)),0),
        (join(("d",1,8),("d",2,8,0)),None),
        (join(("d",1,8),("d",1,7,0)),None),
        (join(("d",1,8),("c",1,8,0)),None),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for config in product((None,0,1),repeat=6):
        cpu_nodes=config[:2]
        mem=dict(zip("abcd",config[2:]))
        for n0,n1 in product(range(3),repeat=2):
            rows=(("a",0,n0),("b",0,n1),("c",1,n1),("d",1,n0))
            check(assess(rows,mem,cpu_nodes)[:2],oracle(rows,mem,cpu_nodes))
            n+=1
    check(n,6561)
    print("SYNTHETIC ONLY: IRQ",IRQ,"device node",DEVICE_NODE,
          "CPU nodes",CPU_NODES,"CPU work",dict(Counter(c for _,c,n in ACCESSES for _ in range(n))))
    print("item cpu node page device weight locality device-relation")
    for name,data in (("mixed",sa),("local",sb),("partial",sc)):
        counts,bounds,rows=data
        print(name,*rows,sep="\n")
        print("local remote unknown / remote interval",counts,bounds)
    print(f"{len(fixed)} fixed + {n} independent placement contrasts passed")


if __name__=="__main__":
    main()
