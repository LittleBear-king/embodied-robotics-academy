"""SYNTHETIC ONLY: preassigned buckets, no hash keys, traffic or system I/O."""
from itertools import product

FLOWS = (("a",0,8), ("b",1,6), ("c",2,2), ("d",3,2))
MAP1 = (0,0,1,1)
MAP2 = (0,1,0,1)
IRQ = ((0,"cpu0",2),(1,"cpu1",2))
WORK_CPU = ("cpu0","cpu1")


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def project(rows, table, queues):
    count, work=[0]*queues,[0]*queues
    for name,bucket,weight in rows:
        if not 0 <= bucket < len(table):
            raise ValueError("unmapped paper bucket")
        queue=table[bucket]
        if not 0 <= queue < queues:
            raise ValueError("unmapped paper queue")
        count[queue]+=1
        work[queue]+=weight
    return tuple(count),tuple(work)


def oracle(rows, table, queues):
    flow_marks=[set() for _ in range(queues)]
    jobs=[set() for _ in range(queues)]
    for q in range(queues):
        for name,bucket,size in rows:
            if bucket in {i for i,k in enumerate(table) if k==q}:
                flow_marks[q].add(name)
                jobs[q].update((name,j) for j in range(size))
    return tuple(map(len,flow_marks)),tuple(map(len,jobs))


def delta(before,after):
    # meaning, source, mapping version, cut, value
    if before[:3]!=after[:3]:
        return "INCOMPARABLE"
    if before[3]>=after[3] or before[4]>after[4]:
        return "DISCONTINUITY"
    return after[4]-before[4]


def main():
    first,second=project(FLOWS,MAP1,2),project(FLOWS,MAP2,2)
    row=("IRQ","cpu0",1,0,30)
    fixed=[
        (first,((2,2),(14,4))), (second,((2,2),(10,8))),
        (sum(first[1]),18), (sum(second[1]),18),
        (dict((c,n) for q,c,n in IRQ),{"cpu0":2,"cpu1":2}),
        (dict(zip(WORK_CPU,first[1])),{"cpu0":14,"cpu1":4}),
        (dict(zip(WORK_CPU[::-1],first[1])),{"cpu1":14,"cpu0":4}),
        (delta(row,("IRQ","cpu0",1,10,32)),2),
        (delta(row,("RX","cpu0",1,10,32)),"INCOMPARABLE"),
        (delta(row,("IRQ","cpu1",1,10,32)),"INCOMPARABLE"),
        (delta(row,("IRQ","cpu0",2,10,32)),"INCOMPARABLE"),
        (delta(row,("IRQ","cpu0",1,0,32)),"DISCONTINUITY"),
        (delta(row,("IRQ","cpu0",1,10,29)),"DISCONTINUITY"),
    ]
    for got,want in fixed:
        check(got,want)
    for rows,table in (((("bad",4,1),),MAP1), (FLOWS,(0,1,2,0))):
        try:
            project(rows,table,2)
        except ValueError:
            pass
        else:
            raise AssertionError((rows,table))
    n=0
    for table in product(range(2),repeat=4):
        for weights in product(range(4),repeat=4):
            rows=tuple((name,bucket,w) for (name,bucket,_),w in zip(FLOWS,weights))
            check(project(rows,table,2),oracle(rows,table,2))
            check(sum(project(rows,table,2)[1]),sum(weights))
            n+=1
    check(n,4096)
    print("SYNTHETIC ONLY: preassigned buckets",FLOWS)
    print("IRQ separate observations:",IRQ)
    for table,(flows,work) in ((MAP1,first),(MAP2,second)):
        print("map",table,"per-queue flows",flows,"work",work,
              "per-CPU work with stated map",dict(zip(WORK_CPU,work)))
    print(f"{len(fixed)+2} fixed + {n} independent label contrasts passed")


if __name__=="__main__":
    main()
