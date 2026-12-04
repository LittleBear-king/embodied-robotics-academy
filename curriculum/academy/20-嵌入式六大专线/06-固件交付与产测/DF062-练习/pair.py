from itertools import product


PARTS = {'U7':'A', 'U8':'A', 'U9':'B'}
FIXTURES = {'F7':('A','R1'), 'F8':('A','R2'), 'F9':('B','R1')}
CONTEXT = ('S1','W2',3)


def event(role, code, tick=2, context=CONTEXT):
    return role, code, tick, context


def assess(rows):
    seen = {'PART':set(), 'FIXTURE':set()}
    for role,code,tick,context in rows:
        if context != CONTEXT or not 2 <= tick < 5:
            return 'OUTSIDE'
        if role not in seen:
            return 'ROLE'
        seen[role].add(code)
    if any(len(values)>1 for values in seen.values()):
        return 'CONFLICT'
    if any(not values for values in seen.values()):
        return 'MISSING'
    unit, = seen['PART']
    jig, = seen['FIXTURE']
    if unit not in PARTS or jig not in FIXTURES:
        return 'UNKNOWN'
    if PARTS[unit] != 'A':
        return 'PART_SCOPE'
    if FIXTURES[jig] != ('A','R2'):
        return 'PAIR_MISMATCH'
    return 'MATCH'


def check(a,b):
    if a!=b:
        raise RuntimeError((a,b))


def main():
    p = event('PART','U7')
    f = event('FIXTURE','F8',4)
    check(assess([p,f]),'MATCH')
    check(assess([f,p,p]),'MATCH')
    check(assess([p]),'MISSING')
    check(assess([p,event('FIXTURE','F7')]),'PAIR_MISMATCH')
    check(assess([p,event('PART','U8'),f]),'CONFLICT')
    check(assess([p,event('FIXTURE','F8',5)]),'OUTSIDE')
    check(assess([p,event('FIXTURE','F8',4,('S1','W2',2))]),'OUTSIDE')
    check(assess([p,event('OTHER','F8')]),'ROLE')
    check(assess([p,event('FIXTURE','ZZ')]),'UNKNOWN')
    check(assess([event('PART','U9'),event('FIXTURE','F9')]),'PART_SCOPE')
    count = 0
    valid = {('U7','F8'),('U8','F8')}
    inside = {2,3,4}
    for unit,jig,t0,t1,reverse,fresh in product(
        ('U7','U8','U9','ZZ'),('F7','F8','F9','ZZ'),range(1,6),range(1,6),
        (False,True),(False,True)
    ):
        rows = [event('PART',unit,t0),event('FIXTURE',jig,t1,
                     CONTEXT if fresh else ('S1','W2',2))]
        if reverse:
            rows.reverse()
        expected = (unit,jig) in valid and {t0,t1} <= inside and fresh
        check(assess(rows)=='MATCH',expected)
        count += 1
    print(f'PASS fixed=10 independent={count} synthetic_only no_execution')


if __name__=='__main__':
    main()
