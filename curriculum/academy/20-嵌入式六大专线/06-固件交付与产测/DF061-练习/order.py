from itertools import product


ORDERS = {'WO-1': ('A', 'R1'), 'WO-2': ('A', 'R2'), 'WO-3': ('B', 'R1')}
UNITS = {('A','007'), ('A','008'), ('B','007')}


def reasons(order, serial, part, revision):
    if None in (order,serial,part,revision):
        return ('MISSING',)
    if order not in ORDERS:
        return ('UNKNOWN_ORDER',)
    expected_part, expected_revision = ORDERS[order]
    result = []
    if part != expected_part:
        result.append('WRONG_PART')
    if revision != expected_revision:
        result.append('WRONG_REVISION')
    if (part,serial) not in UNITS:
        result.append('UNIT_UNPROVEN')
    return tuple(result) or ('MATCH',)


def check(actual, expected):
    if actual != expected:
        raise RuntimeError((actual, expected))


def main():
    check(reasons('WO-1','007','A','R1'), ('MATCH',))
    check(reasons('WO-3','007','B','R1'), ('MATCH',))
    check(reasons('WO-2','007','A','R1'), ('WRONG_REVISION',))
    check(reasons('WO-1','007','B','R2'), ('WRONG_PART','WRONG_REVISION'))
    check(reasons('WO-1','7','A','R1'), ('UNIT_UNPROVEN',))
    check(reasons('WO-1',None,'A','R1'), ('MISSING',))
    check(reasons('WO-9','007','A','R1'), ('UNKNOWN_ORDER',))
    check(reasons('WO-1','008','B','R2'), ('WRONG_PART','WRONG_REVISION','UNIT_UNPROVEN'))
    good = {('WO-1','007','A','R1'),('WO-1','008','A','R1'),('WO-2','007','A','R2'),
            ('WO-2','008','A','R2'),('WO-3','007','B','R1')}
    count = 0
    for row in product(('WO-1','WO-2','WO-3','WO-9',None),
                       ('007','008','7',None),('A','B','C',None),('R1','R2',None)):
        check(reasons(*row)==('MATCH',),row in good)
        count += 1
    print(f'PASS fixed=8 independent={count} synthetic_only no_execution')


if __name__ == '__main__':
    main()
