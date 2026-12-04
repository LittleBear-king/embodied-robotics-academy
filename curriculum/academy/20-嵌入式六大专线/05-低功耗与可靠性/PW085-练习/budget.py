"""Synthetic serial deadline arithmetic; nothing is persisted."""
from itertools import combinations_with_replacement, product

def classify(lo,hi):
    return 'covered' if lo>0 else 'excluded' if hi<=0 else 'mixed'

def scan(horizon, stages, receipt, valid):
    if not valid:
        return ('unknown','unknown')
    lo=horizon[0]-sum(t[1] for t in stages)
    hi=horizon[1]-sum(t[0] for t in stages)
    return classify(lo,hi),classify(lo-receipt[1],hi-receipt[0])

def oracle(horizon, stages, receipt, valid):
    if not valid:
        return ('unknown','unknown')
    vals=[set(),set()]
    for h,a,b,r in product(*(range(x,y+1) for x,y in (horizon,*stages,receipt))):
        vals[0].add(a+b<h)
        vals[1].add(a+b+r<h)
    labels={frozenset((True,)):'covered',frozenset((False,)):'excluded',
            frozenset((False,True)):'mixed'}
    return tuple(labels[frozenset(v)] for v in vals)

def main():
    cases=[
        (((6,6),((2,2),(2,2)),(1,1),True),('covered','covered')),
        (((5,5),((2,2),(2,2)),(1,1),True),('covered','excluded')),
        (((4,4),((2,2),(2,2)),(0,0),True),('excluded','excluded')),
        (((4,6),((2,2),(2,2)),(1,1),True),('mixed','mixed')),
        (((6,6),((1,2),(1,3)),(0,2),True),('covered','mixed')),
        (((6,6),((1,2),(1,3)),(0,2),False),('unknown','unknown')),
        (((0,0),((0,0),(0,0)),(0,0),True),('excluded','excluded')),
        (((1,1),((0,0),(0,0)),(0,0),True),('covered','covered')),
    ]
    for args,want in cases:
        if scan(*args)!=want or oracle(*args)!=want:
            raise RuntimeError(args)
    domains=tuple(combinations_with_replacement(range(5),2))
    checks=0
    for h,a,b,r,valid in product(domains,domains,domains,domains,(False,True)):
        args=(h,(a,b),r,valid)
        if scan(*args)!=oracle(*args):
            raise RuntimeError(args)
        checks+=1
    print(f'anchors=8 checks={checks} no_io=true')
if __name__=='__main__':
    main()
