from itertools import product


ROUTE = ('BIND', 'TEST', 'REVIEW')
SCOPE = ('WO-2', 'U7', 3, 'R2')


def replay(rows, closed):
    k = 0
    audit = []
    for scope, step in rows:
        if scope != SCOPE:
            audit.append('FOREIGN')
        elif step not in ROUTE:
            audit.append('UNKNOWN')
        elif k < len(ROUTE) and step == ROUTE[k]:
            k += 1
        elif step in ROUTE[:k]:
            audit.append('REPEAT')
        else:
            audit.append('SKIP')
    status = 'HOLD' if audit else ('COMPLETE' if k == len(ROUTE)
                                  else 'MISSING' if closed else 'PENDING')
    return ROUTE[k:], tuple(audit), status


def check(a,b):
    if a != b:
        raise RuntimeError((a,b))


def rows(*steps):
    return [(SCOPE, step) for step in steps]


def main():
    check(replay(rows('BIND','TEST','REVIEW'),True),((),(),'COMPLETE'))
    check(replay(rows('BIND','REVIEW'),True),(('TEST','REVIEW'),('SKIP',),'HOLD'))
    check(replay(rows('BIND','TEST'),True),(('REVIEW',),(),'MISSING'))
    check(replay(rows('BIND','TEST'),False),(('REVIEW',),(),'PENDING'))
    check(replay(rows('BIND','REVIEW','TEST','REVIEW'),True),((),('SKIP',),'HOLD'))
    check(replay(rows('BIND','BIND','TEST','REVIEW'),True),((),('REPEAT',),'HOLD'))
    check(replay(rows('BIND','TEST')+[(('WO-2','U7',2,'R2'),'REVIEW')],True),
          (('REVIEW',),('FOREIGN',),'HOLD'))
    check(replay(rows('BIND','ELSE'),True),(('TEST','REVIEW'),('UNKNOWN',),'HOLD'))
    check(replay([],True),(ROUTE,(),'MISSING'))
    exact = {():0,('BIND',):1,('BIND','TEST'):2,('BIND','TEST','REVIEW'):3}
    count = 0
    for n in range(6):
        for trace in product(('BIND','TEST','REVIEW','ELSE'),repeat=n):
            for closed in (False,True):
                expected = ('HOLD' if trace not in exact else
                            'COMPLETE' if exact[trace]==3 else 'MISSING' if closed else 'PENDING')
                check(replay(rows(*trace),closed)[2],expected)
                count += 1
    print(f'PASS fixed=9 independent={count} synthetic_only no_execution')


if __name__ == '__main__':
    main()
