from itertools import product

REQUIRED = frozenset({'failure','identity','view'})

def review(recovered, sealed, bindings, retain, held):
    if not recovered:
        return ('RECOVERY_UNPROVEN',())
    if not sealed:
        return ('ARCHIVE_UNSEALED',())
    missing = tuple(sorted(REQUIRED - frozenset(k for k,g in bindings if g==2)))
    if missing:
        return ('ARCHIVE_UNPROVEN',missing)
    if held:
        return ('PRESERVE_HOLD',())
    if not retain:
        return ('RETENTION_UNPROVEN',())
    return ('PAPER_TRANSIENT_ELIGIBLE',())

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    good = tuple((key,2) for key in sorted(REQUIRED))
    fixtures = (
        ((False,True,good,True,False), ('RECOVERY_UNPROVEN',())),
        ((True,False,good,True,False), ('ARCHIVE_UNSEALED',())),
        ((True,True,good[:2],True,False), ('ARCHIVE_UNPROVEN',('view',))),
        ((True,True,good[:2]+(('view',1),),True,False), ('ARCHIVE_UNPROVEN',('view',))),
        ((True,True,good[:2]+(good[0],),True,False), ('ARCHIVE_UNPROVEN',('view',))),
        ((True,True,good,True,True), ('PRESERVE_HOLD',())),
        ((True,True,good,False,False), ('RETENTION_UNPROVEN',())),
        ((True,True,good,True,False), ('PAPER_TRANSIENT_ELIGIBLE',())),
    )
    for case,want in fixtures:
        check(review(*case),want)
    keys = tuple(sorted(REQUIRED))
    count = 0
    for recovered,sealed,held,retain,a,b,c in product((False,True),repeat=7):
        bits = (a,b,c)
        lacks = tuple(keys[i] for i in range(3) if not bits[i])
        flag = (recovered,sealed,all(bits),not held,retain,False).index(False)
        labels = ('RECOVERY_UNPROVEN','ARCHIVE_UNSEALED','ARCHIVE_UNPROVEN','PRESERVE_HOLD','RETENTION_UNPROVEN','PAPER_TRANSIENT_ELIGIBLE')
        check(review(recovered,sealed,tuple((k,1+v) for k,v in zip(keys,bits)),retain,held),
              (labels[flag],lacks if flag==2 else ()))
        count += 1
    print(f'PASS fixed={len(fixtures)} independent={count} synthetic_no_delete')

if __name__=='__main__':
    main()
