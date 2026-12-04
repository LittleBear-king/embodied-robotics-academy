from itertools import product

COMMON=('COMPAT','SOURCE','COVERAGE','DOWNLOAD','WRITE','PENDING','ENTER')
NEW=COMMON+('HEALTH','CONFIRM','NEW_READ')
OLD=('STOP','OLD_SELECTED','OLD_READ','ARCHIVE')
KNOWN=frozenset(NEW+OLD)

def inspect(rows):
    seen=set()
    pos=-1
    for index,gen,kind in rows:
        if type(index) is not int or index<=pos or kind not in KNOWN:
            return 'INVALID'
        pos=index
        if gen!=2:
            continue
        if kind=='STOP':
            if 'CONFIRM' not in seen:
                seen.add(kind)
        elif kind in OLD:
            step=OLD.index(kind)
            if all(e in seen for e in OLD[:step]):
                seen.add(kind)
        elif 'STOP' not in seen:
            step=NEW.index(kind)
            if all(e in seen for e in NEW[:step]):
                seen.add(kind)
    if 'NEW_READ' in seen:
        return 'NEW_EVIDENCED'
    if 'ARCHIVE' in seen:
        return 'OLD_EVIDENCED'
    if 'STOP' in seen:
        return 'STOPPED_UNPROVEN'
    if 'CONFIRM' in seen:
        return 'CONFIRMED_VIEW_UNPROVEN'
    return 'INCOMPLETE'

def trace(*events):
    return tuple((i,2,k) for i,k in enumerate(events))

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    fixtures=(
        (trace(*NEW),'NEW_EVIDENCED'),
        (trace(*COMMON,'STOP',*OLD[1:]),'OLD_EVIDENCED'),
        (trace(*COMMON,'STOP','OLD_SELECTED','ARCHIVE'),'STOPPED_UNPROVEN'),
        (trace(*COMMON,'STOP','OLD_SELECTED','OLD_READ'),'STOPPED_UNPROVEN'),
        (trace(*COMMON,'STOP','HEALTH','CONFIRM','NEW_READ'),'STOPPED_UNPROVEN'),
        (trace(*COMMON,'CONFIRM','HEALTH','NEW_READ'),'INCOMPLETE'),
        (trace(*NEW[:-1],'STOP',*OLD[1:]),'CONFIRMED_VIEW_UNPROVEN'),
        (trace(*NEW[:8],*NEW[9:]) + ((10,1,'CONFIRM'),),'INCOMPLETE'),
        (((0,2,'COMPAT'),(0,2,'SOURCE')),'INVALID'),
    )
    for rows,want in fixtures:
        check(inspect(rows),want)
    cuts=0
    for plan,gold in ((NEW,('INCOMPLETE',)*9+('CONFIRMED_VIEW_UNPROVEN','NEW_EVIDENCED')),
                      (COMMON+OLD,('INCOMPLETE',)*8+('STOPPED_UNPROVEN',)*3+('OLD_EVIDENCED',))):
        for cut,want in enumerate(gold):
            check(inspect(trace(*plan[:cut])),want)
            cuts+=1
    n=0
    for plan, arm in ((NEW,0),(COMMON+OLD,1)):
        for bits in product((False,True),repeat=len(plan)):
            rows=tuple((i,2 if b else 1,k) for i,(k,b) in enumerate(zip(plan,bits)))
            if arm:
                want=('INCOMPLETE' if not bits[7] else
                      'OLD_EVIDENCED' if all(bits[7:]) else 'STOPPED_UNPROVEN')
            else:
                want=('INCOMPLETE' if not all(bits[:9]) else
                      'NEW_EVIDENCED' if bits[9] else 'CONFIRMED_VIEW_UNPROVEN')
            check(inspect(rows),want)
            n+=1
    print(f'PASS fixed={len(fixtures)} cuts={cuts} independent={n} synthetic_only')

if __name__=='__main__':
    main()
