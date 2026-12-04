from itertools import permutations, product

cells=(('F0','P0'),('F0','P1'),('F1','P0'),('F1','P1'))

def review(rows):
    chosen={}
    for fixture,piece,rule,value in rows:
        if rule!='R2':
            continue
        key=(fixture,piece)
        if key not in cells or value not in ('PASS','FAIL'):
            return 'INVALID'
        if key in chosen and chosen[key]!=value:
            return 'CONFLICT'
        chosen[key]=value
    if len(chosen)!=4:
        return 'UNPROVEN'
    bad={k for k,v in chosen.items() if v=='FAIL'}
    if not bad:
        return 'NONE_OBSERVED'
    if len(bad)==2:
        if len({f for f,_ in bad})==1:
            return 'TRACKS_FIXTURE'
        if len({p for _,p in bad})==1:
            return 'TRACKS_PIECE'
    return 'NOT_ISOLATED'

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    labels=('NONE_OBSERVED','NOT_ISOLATED','NOT_ISOLATED','TRACKS_FIXTURE',
            'NOT_ISOLATED','TRACKS_PIECE','NOT_ISOLATED','NOT_ISOLATED',
            'NOT_ISOLATED','NOT_ISOLATED','TRACKS_PIECE','NOT_ISOLATED',
            'TRACKS_FIXTURE','NOT_ISOLATED','NOT_ISOLATED','NOT_ISOLATED')
    base=tuple((*k,'R2','PASS') for k in cells)
    fixed=(
        (base,'NONE_OBSERVED'),
        (base[:3],'UNPROVEN'),
        (base[:3]+((*cells[3],'R1','PASS'),),'UNPROVEN'),
        (base[:3]+(base[0],),'UNPROVEN'),
        (base+((*cells[0],'R2','FAIL'),),'CONFLICT'),
        (base+((*cells[0],'R1','FAIL'),),'NONE_OBSERVED'),
        (base+(('F9','P0','R2','PASS'),),'INVALID'),
    )
    for rows,want in fixed:
        check(review(rows),want)
    n=0
    for mask,order in product(range(16),permutations(range(4))):
        rows=tuple((*cells[i],'R2',('PASS','FAIL')[(mask>>i)&1]) for i in order)
        check(review(rows),labels[mask])
        n+=1
    print(f'PASS fixed={len(fixed)} independent={n} synthetic_only')

if __name__=='__main__':
    main()
