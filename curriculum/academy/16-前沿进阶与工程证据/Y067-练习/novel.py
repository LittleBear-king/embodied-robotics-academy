"""Purely synthetic identity edges and outcomes. No external input."""
from itertools import product
from fractions import Fraction as Q

O=('a','b','c')
T=('p','q','r')
GRID=tuple(product(O,T))
S=frozenset((('a','p'),('a','q'),('b','p')))

def must(test, info):
    if not test:
        raise RuntimeError(info)

def category(s,o,t):
    if (o,t) in s:
        return 'seen'
    object_seen=o in {x for x,_ in s}
    task_seen=t in {y for _,y in s}
    return {(True,True):'recombine',(True,False):'task',
            (False,True):'object',(False,False):'both'}[object_seen,task_seen]

def matrix(s):
    cells=[[int((o,t) in s) for t in T] for o in O]
    return {(o,t):(cells[i][j],sum(cells[i])>0,
                    sum(row[j] for row in cells)>0)
            for i,o in enumerate(O) for j,t in enumerate(T)}

def interaction(c):
    a,b,c_,d=c
    return (d-c_)-(b-a)

def oracle(cells):
    worlds=product(*((Q(0),Q(1)) if x is None else (x,) for x in cells))
    return {sum(sign*x for x,sign in zip(w,(1,-1,-1,1))) for w in worlds}

def interval(cells):
    c=[(0,1) if x is None else (x,x) for x in cells]
    a,b,e,d=c
    return a[0]+d[0]-b[1]-e[1],a[1]+d[1]-b[0]-e[0]

def main():
    anchors={('a','p'):'seen',('b','q'):'recombine',('c','p'):'object',
             ('a','r'):'task',('c','r'):'both'}
    must(all(category(S,*k)==v for k,v in anchors.items()),'anchor')
    decode={'seen':(1,True,True),'recombine':(0,True,True),
            'object':(0,False,True),'task':(0,True,False),'both':(0,False,False)}
    edges=0
    for flags in product((0,1),repeat=9):
        s={key for on,key in zip(flags,GRID) if on}
        m=matrix(s)
        for k,h in m.items():
            must(decode[category(s,*k)]==h,(flags,k))
            edges+=1
    must(edges==4608,edges)
    rates=(Q(1),Q(3,4),Q(3,4),Q(1,4))
    must(interaction(rates)==Q(-1,4),'contrast')
    missing=(Q(1),Q(3,4),Q(3,4),None)
    must(interval(missing)==(Q(-1,2),Q(1,2)),'unmeasured not zero')
    worlds=0
    for v in product((Q(0),Q(1,4),Q(1,2),Q(3,4),Q(1),None),repeat=4):
        s=oracle(v)
        must(interval(v)==(min(s),max(s)),v)
        worlds+=1
    must(worlds==1296,worlds)
    print('anchors: seen; recombine; object; task; both')
    print('interaction=-1/4; missing joint cell bounds=[-1/2,1/2]')
    print('edge classifications=4608; independent cell interval checks=1296')

if __name__=='__main__':
    main()
