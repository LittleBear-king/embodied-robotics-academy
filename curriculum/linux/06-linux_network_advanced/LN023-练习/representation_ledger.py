"""SYNTHETIC ONLY: range representations, no bytes, packets or I/O."""
from collections import Counter
from itertools import product

# cut, cpu, stream, start, end (all ranges are paper coordinates)
RX = ((0,"c0","a",0,4),(0,"c0","a",4,8),(0,"c0","a",8,12),
      (0,"c0","b",0,3),(1,"c1","a",12,16),(1,"c1","a",16,18))
IRQ = ((0,"c0"),(1,"c1"))
POLL = ((0,"c0"),(1,"c1"))  # separate fixture evidence, equal counts by choice
TX = (("c0","x",0,11,4),("c1","y",0,3,4))


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def group(rows, cap):
    out=[]
    for win,cpu,stream,lo,hi in rows:
        prefix=(win,cpu,stream)
        if out and out[-1][:3] == prefix and out[-1][-1] == lo and hi-out[-1][-2] <= cap:
            out[-1]=(*prefix,out[-1][-2],hi)
        else:
            out.append((win,cpu,stream,lo,hi))
    return tuple(out)


def group_oracle(rows,cap):
    groups=[]
    labels=[]
    for w,c,f,l,h in rows:
        label=(w,c,f)
        new=list(range(l,h))
        if not groups or labels[-1]!=label or groups[-1][-1]+1!=new[0] or len(groups[-1]+new)>cap:
            groups.append(new)
            labels.append(label)
        else:
            groups[-1].extend(new)
    return tuple((*k,g[0],g[-1]+1) for k,g in zip(labels,groups))


def segment(lo,hi,maximum):
    if not (0<=lo<hi and maximum>0):
        raise ValueError("bad paper range")
    return tuple((a,min(hi,a+maximum)) for a in range(lo,hi,maximum))


def count(rows, col):
    return dict(Counter(r[col] for r in rows))


def mass(rows):
    return sum(r[-1]-r[-2] for r in rows)


def labels(rows):
    return Counter((w,c,f,b) for w,c,f,l,h in rows for b in range(l,h))


def main():
    joined=group(RX,8)
    fixed=[
        (count(IRQ,1),{"c0":1,"c1":1}),
        (count(RX,1),{"c0":4,"c1":2}),
        (count(joined,1),{"c0":3,"c1":1}),
        (joined,((0,"c0","a",0,8),(0,"c0","a",8,12),(0,"c0","b",0,3),
                 (1,"c1","a",12,18))),
        (mass(RX),21),(mass(joined),21),(labels(RX),labels(joined)),
        (len(group(((0,"c0","a",0,2),(0,"c0","a",3,4)),8)),2),
        (len(group(((0,"c0","a",0,2),(1,"c0","a",2,4)),8)),2),
        (len(group(((0,"c0","a",0,2),(0,"c1","a",2,4)),8)),2),
        (len(group(((0,"c0","a",0,2),(0,"c0","b",2,4)),8)),2),
        (segment(0,11,4),((0,4),(4,8),(8,11))),
        (segment(3,7,4),((3,7),)),(segment(5,6,4),((5,6),)),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    # Regular contiguous spans with independently varied labels and capacities.
    for modes in product(range(4),repeat=4):
        rows=tuple((m//2,"c0","a" if m%2 else "b",i,i+1) for i,m in enumerate(modes))
        for cap in range(1,6):
            out=group(rows,cap)
            check(out,group_oracle(rows,cap))
            check(labels(out),labels(rows))
            n+=1
    m=0
    for lo,width,limit in product(range(5),range(1,13),range(1,8)):
        buckets={}
        for offset,label in enumerate(range(lo,lo+width)):
            buckets.setdefault(offset//limit,[]).append(label)
        check(segment(lo,lo+width,limit),tuple((q[0],q[-1]+1) for q in buckets.values()))
        m+=1
    check((n,m),(1280,420))
    print("SYNTHETIC ONLY: input and receive-stage ranges",RX,joined)
    print("IRQ",count(IRQ,1),"poll",count(POLL,1),"Rx work",count(RX,1),
          "upper Rx work",count(joined,1),"net labels",mass(RX),mass(joined))
    print("Tx upstream",count(TX,0),"Tx projection",
          {c:segment(l,h,k) for c,f,l,h,k in TX})
    print(f"{len(fixed)} fixed + {n} grouping + {m} segmentation contrasts passed")


if __name__=="__main__":
    main()
