from itertools import product

def calibrate(reference, indicated, generation):
    return ('RELATION',generation,indicated-reference)

def adjust(state, delta):
    generation,offset=state
    return generation+1,offset+delta

def inspect(state, observed_generation, residual, bound):
    if residual is None or observed_generation!=state[0]:
        return 'UNPROVEN'
    lo,hi=residual
    if lo>hi or bound<0:
        return 'INVALID'
    if lo>=-bound and hi<=bound:
        return 'PAPER_CONFORMS'
    if hi < -bound or lo > bound:
        return 'PAPER_NONCONFORMS'
    return 'UNPROVEN'

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    state=(1,2)
    check(calibrate(10,12,1),('RELATION',1,2))
    nxt=adjust(state,-2)
    check((state,nxt),((1,2),(2,0)))
    fixtures=(
        ((state,1,(2,2),1),'PAPER_NONCONFORMS'),
        ((nxt,1,(0,0),1),'UNPROVEN'),
        ((nxt,2,None,1),'UNPROVEN'),
        ((nxt,2,(-1,1),1),'PAPER_CONFORMS'),
        ((nxt,2,(0,2),1),'UNPROVEN'),
        ((nxt,2,(-3,-2),1),'PAPER_NONCONFORMS'),
        ((nxt,2,(1,0),1),'INVALID'),
    )
    for args,want in fixtures:
        check(inspect(*args),want)
    n=0
    for span,bound,old in product(((a,b) for a in range(-3,4) for b in range(a,4)),range(3),(False,True)):
        covered={abs(v)<=bound for v in range(span[0],span[1]+1)}
        expected='UNPROVEN' if old or len(covered)>1 else 'PAPER_CONFORMS' if True in covered else 'PAPER_NONCONFORMS'
        check(inspect(nxt,1 if old else 2,span,bound),expected)
        n+=1
    print(f'PASS fixed={len(fixtures)+2} independent={n} synthetic_only')

if __name__=='__main__':
    main()
