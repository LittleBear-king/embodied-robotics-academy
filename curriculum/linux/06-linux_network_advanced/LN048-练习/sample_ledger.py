"""Synthetic integer labels. No interfaces, kernel objects, clock, or incoming data."""
from itertools import product
from fractions import Fraction

LABELS=tuple(i%3==0 for i in range(12))

def report(labels, every, phase, losses):
    number = len(labels)
    selected = tuple(range(phase, number, every))
    if not set(losses) <= set(selected):
        return 'BAD_LEDGER'
    loss = set(losses)
    arrived=tuple(i for i in selected if i not in loss)
    yes=sum(labels[i] for i in arrived)
    return (len(selected),len(arrived),yes,
            (yes,yes+number-len(arrived)),
            None if loss else every*yes)

def independent(labels,every,phase,losses):
    selected = {i for i,_ in enumerate(labels) if i%every==phase}
    if set(losses)-selected:
        return 'BAD_LEDGER'
    known=selected-set(losses)
    positives={i for i in known if labels[i]}
    unknown=set(range(len(labels)))-known
    possible={len(positives|{i for i,p in zip(sorted(unknown),choice) if p})
              for choice in product((False,True),repeat=len(unknown))}
    return (len(selected),len(known),len(positives),(min(possible),max(possible)),
            every*len(positives) if known==selected else None)

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    a=report(LABELS,3,0,())
    b=report(LABELS,3,1,())
    c=report(LABELS,3,0,(3,))
    fixed=[('phase0',a,(4,4,4,(4,12),12)),
           ('phase1',b,(4,4,0,(0,8),0)),
           ('loss',c,(4,3,3,(3,12),None)),
           ('empty-phase',report((True,),3,2,()),(0,0,0,(0,1),0)),
           ('outside-loss',report(LABELS,3,0,(1,)),'BAD_LEDGER'),
           ('mean-over-phases',sum(Fraction(report(LABELS,3,p,())[-1],3)
                                   for p in range(3)),Fraction(4))]
    for t in fixed: check(*t)
    grid=0
    for n in range(1,7):
        for v in product((False,True),repeat=n):
            for k in (1,2,3):
                for p in range(k):
                    sel=tuple(range(p,n,k))
                    masks=((),)+tuple((i,) for i in sel)
                    for lost in masks:
                        check((v,k,p,lost),report(v,k,p,lost),independent(v,k,p,lost)); grid+=1
    print('LN048 synthetic sampling ledger')
    print(f'fixed={len(fixed)} completion_grid={grid}')
    print('population=12 true_positive=4 phase0 weighted=12 phase1 weighted=0')
    print('before loss selected=4 delivered=4; after one loss selected=4 delivered=3')
    print('after loss identification interval=[3,12]; weighting withheld')

if __name__=='__main__': main()
