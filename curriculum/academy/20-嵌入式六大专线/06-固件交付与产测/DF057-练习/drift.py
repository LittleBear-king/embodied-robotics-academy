from itertools import product
SLOTS=(0,1,2,3)

def review(rows):
    table={}
    for key,t,ref,witness in rows:
        if key!='SAME':
            continue
        if type(t) is not int or t not in SLOTS or type(ref) is not int or type(witness) is not int:
            return ('INVALID',())
        if t in table and table[t]!=(ref,witness):
            return ('CONFLICT',())
        table[t]=ref,witness
    if len(table)!=4:
        return ('UNPROVEN',())
    ref,witness=zip(*(table[t] for t in SLOTS))
    diff=tuple(a-b for a,b in zip(ref,witness))
    changes=tuple(b-a for a,b in zip(diff,diff[1:]))
    if max(witness)-min(witness)>1:
        return ('SYSTEM_REVIEW',diff)
    if all(z>0 for z in changes) and diff[-1]-diff[0]>=3 or all(z<0 for z in changes) and diff[0]-diff[-1]>=3:
        return ('PAPER_HOLD_REFERENCE',diff)
    return ('NO_PATTERN_OBSERVED',diff)

def rows(ref,wit):
    return tuple(('SAME',t,x,y) for t,(x,y) in enumerate(zip(ref,wit)))

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    zero=(0,0,0,0)
    moving=rows((0,1,2,3),zero)
    cases=(
        (moving,('PAPER_HOLD_REFERENCE',(0,1,2,3))),
        (moving[::-1],('PAPER_HOLD_REFERENCE',(0,1,2,3))),
        (rows((3,2,1,0),zero),('PAPER_HOLD_REFERENCE',(3,2,1,0))),
        (rows((0,1,2,3),(0,1,2,3)),('SYSTEM_REVIEW',zero)),
        (rows((0,0,0,3),zero),('NO_PATTERN_OBSERVED',(0,0,0,3))),
        (moving[:-1],('UNPROVEN',())),
        (moving[:-1]+(('OTHER',3,3,0),),('UNPROVEN',())),
        (moving+(('SAME',3,2,0),),('CONFLICT',())),
    )
    for data,want in cases:
        check(review(data),want)
    n=0
    for ref,wit in product(product(range(4),repeat=4),product(range(2),repeat=4)):
        diff=tuple(r-w for r,w in zip(ref,wit))
        monotonic=tuple(sorted(set(diff))) in (diff,diff[::-1])
        check(review(rows(ref,wit)),('PAPER_HOLD_REFERENCE' if monotonic else 'NO_PATTERN_OBSERVED',diff))
        n+=1
    print(f'PASS fixed={len(cases)} independent={n} synthetic_only')
if __name__=='__main__':
    main()
