from itertools import product

REQUIRED=('IDENTITY','PARTS','LIMIT','GUARD')
VALID=('YES','NO','UNKNOWN')

def classify(rows, attempt):
    bag={key:set() for key in REQUIRED}
    for g,key,state in rows:
        if g!=attempt:
            continue
        if key not in bag or state not in VALID:
            return ('INVALID',(),())
        bag[key].add(state)
    denied=tuple(k for k in REQUIRED if 'NO' in bag[k])
    unresolved=tuple(k for k in REQUIRED if bag[k] not in ({'YES'},{'NO'}))
    outcome='BLOCK' if denied else 'UNPROVEN' if unresolved else 'PAPER_ELIGIBLE'
    return (outcome,denied,unresolved)

def check(g,w):
    if g!=w:
        raise RuntimeError(f'{g!r} != {w!r}')

def main():
    clean=tuple((2,k,'YES') for k in REQUIRED)
    cases=(
        (clean, ('PAPER_ELIGIBLE',(),())),
        ((clean[0],(2,'PARTS','NO'),*clean[2:]), ('BLOCK',('PARTS',),())),
        ((clean[0],*clean[2:]), ('UNPROVEN',(),('PARTS',))),
        ((clean[0],(1,'PARTS','YES'),*clean[2:]), ('UNPROVEN',(),('PARTS',))),
        ((clean[0],(2,'PARTS','NO'),clean[2]), ('BLOCK',('PARTS',),('GUARD',))),
        ((clean[0],clean[1],clean[1],clean[2]), ('UNPROVEN',(),('GUARD',))),
        (clean+((2,'PARTS','NO'),), ('BLOCK',('PARTS',),('PARTS',))),
        (clean+((2,'PARTS','UNKNOWN'),), ('UNPROVEN',(),('PARTS',))),
        (clean+((2,'PARTS','OK'),), ('INVALID',(),())),
    )
    for rows,want in cases:
        check(classify(rows,2),want)
    n=0
    for combo in product(range(4),repeat=4):
        rows=tuple((1 if j==0 else 2,k,('YES','UNKNOWN','NO','YES')[j]) for k,j in zip(REQUIRED,combo))
        want=('BLOCK' if 2 in combo else 'UNPROVEN' if min(combo)<2 else 'PAPER_ELIGIBLE',
              tuple(k for k,j in zip(REQUIRED,combo) if j==2),
              tuple(k for k,j in zip(REQUIRED,combo) if j<2))
        check(classify(rows,2),want)
        n+=1
    print(f'PASS fixed={len(cases)} independent={n} synthetic_no_enable')

if __name__=='__main__':
    main()
