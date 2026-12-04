"""Fictional score and conservative scope gate. No device or life model."""
from itertools import product

def score(xs):
    return sum(x*x for x in xs)+sum(abs(x-y) for x,y in zip(xs,xs[1:]))

def tally(xs):
    static=sum(2*k-1 for x in xs for k in range(1,x+1))
    edge=sum((a>=k)!=(b>=k) for a,b in zip(xs,xs[1:]) for k in (1,2))
    return static+edge

PROFILES=tuple(product(range(3),repeat=4))
BASE=('v1','map-a',(2,2,0,0))
def gate(v,m,x):
    if None in (v,m,x):
        return 'unknown'
    return 'eligible' if (v,m,x)==BASE else 'review'

def witness(v,m,x):
    fields=(v,m,x)
    miss=sum(z is None for z in fields)
    if miss:
        return 'unknown'
    equal=sum(a==b for a,b in zip(fields,BASE))
    return 'review' if equal!=3 else 'eligible'

def main():
    anchors=[
        ('v1','map-a',(2,2,0,0),10,'eligible'),
        ('v1','map-a',(2,0,2,0),14,'review'),
        ('v1','map-a',(0,0,2,2),10,'review'),
        ('v2','map-a',(2,2,0,0),10,'review'),
        ('v1','map-b',(2,2,0,0),10,'review'),
        ('v2',None,(2,2,0,0),10,'unknown'),
        ('v1','map-a',(1,1,1,1),4,'review'),
        ('v1','map-a',None,None,'unknown'),
    ]
    for v,m,x,a,b in anchors:
        if (None if x is None else score(x))!=a or gate(v,m,x)!=b or witness(v,m,x)!=b:
            raise RuntimeError((v,m,x))
    checks=0
    for v,m,x in product(('v1','v2',None),('map-a','map-b',None),(*PROFILES,None)):
        if gate(v,m,x)!=witness(v,m,x):
            raise RuntimeError((v,m,x))
        if x is not None and score(x)!=tally(x):
            raise RuntimeError(x)
        checks+=1
    print(f'anchors=8 checks={checks} profiles={len(PROFILES)} no_io=true')
if __name__=='__main__':
    main()
