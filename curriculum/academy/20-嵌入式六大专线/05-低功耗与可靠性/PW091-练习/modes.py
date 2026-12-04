"""Toy desktop mission time accounting; no runtime observations."""
from itertools import product

KINDS=('wait','respond','active','settle','gap','conflict')

def scan(n,rows):
    edges=sorted({0,n}|{x for a,b,k in rows for x in (a,b)})
    out={k:0 for k in KINDS}
    for a,b in zip(edges,edges[1:]):
        ks={k for l,h,k in rows if l<=a<h}
        key='gap' if not ks else next(iter(ks)) if len(ks)==1 else 'conflict'
        out[key]+=b-a
    return tuple(out.values())

def oracle(n,rows):
    bins=[[] for _ in range(n)]
    for a,b,k in rows:
        for i in range(a,b):
            bins[i].append(k)
    out=[0]*6
    for marks in bins:
        if not marks:
            idx=4
        elif any(x!=marks[0] for x in marks[1:]):
            idx=5
        else:
            idx=KINDS.index(marks[0])
        out[idx]+=1
    return tuple(out)

def main():
    anchors=[
        (0,(),(0,0,0,0,0,0)),
        (8,(),(0,0,0,0,8,0)),
        (8,((0,3,'wait'),(3,4,'respond'),(4,5,'active'),(5,6,'settle')),(3,1,1,1,2,0)),
        (3,((0,2,'wait'),(1,3,'active')),(1,0,1,0,0,1)),
        (3,((0,2,'wait'),(1,3,'wait')),(3,0,0,0,0,0)),
        (3,((0,1,'wait'),(1,3,'active')),(1,0,2,0,0,0)),
        (3,((0,1,'wait'),(2,3,'active')),(1,0,1,0,1,0)),
        (3,((1,3,'settle'),(1,3,'respond'),(1,3,'active')),(0,0,0,0,1,2)),
    ]
    for n,rows,want in anchors:
        if scan(n,rows)!=want or oracle(n,rows)!=want:
            raise RuntimeError((n,rows))
    checks=0
    for n in range(5):
        pool=tuple((a,b,k) for a in range(n) for b in range(a+1,n+1) for k in KINDS[:4])
        for count in range(4):
            for rows in product(pool,repeat=count):
                u,v=scan(n,rows),oracle(n,rows)
                if u!=v or sum(u)!=n:
                    raise RuntimeError((n,rows))
                checks+=1
    print(f'anchors=8 checks={checks} no_io=true')
if __name__=='__main__':
    main()
