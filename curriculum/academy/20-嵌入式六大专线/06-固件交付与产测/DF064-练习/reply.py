from itertools import product


OLD = ('WO-2','U7',3,'R2','Q1')
NEW = ('WO-2','U8',4,'R2','Q2')
OLD_RANGE = range(1,5)
NEW_RANGE = range(5,9)


def receive(current, accepted, key, tick, value):
    window = OLD_RANGE if current == OLD else NEW_RANGE
    if key != current:
        return accepted, 'FOREIGN'
    if tick not in window:
        return accepted, 'OUTSIDE'
    if accepted is None:
        return value, 'TAKEN'
    if value == accepted:
        return accepted, 'REPEAT'
    return accepted, 'CONFLICT'


def replay(replies):
    accepted = None
    audit = []
    for key, tick, value in replies:
        accepted, state = receive(NEW, accepted, key, tick, value)
        audit.append(state)
    return accepted, tuple(audit)


def check(actual, expected):
    if actual != expected:
        raise RuntimeError((actual, expected))


def main():
    check(receive(OLD, None, OLD, 4, 7),(7,'TAKEN'))
    check(receive(OLD, None, OLD, 5, 7),(None,'OUTSIDE'))
    check(replay([(OLD,6,7),(NEW,7,4)]),(4,('FOREIGN','TAKEN')))
    check(replay([(NEW,6,4),(OLD,7,7)]),(4,('TAKEN','FOREIGN')))
    check(replay([(NEW,5,4),(NEW,8,4)]),(4,('TAKEN','REPEAT')))
    check(replay([(NEW,5,4),(NEW,6,7)]),(4,('TAKEN','CONFLICT')))
    check(replay([(NEW,9,4)]),(None,('OUTSIDE',)))
    check(replay([(NEW[:-1]+('Q1',),6,7)]),(None,('FOREIGN',)))
    alternatives = (OLD,NEW,NEW[:-1]+('Q1',))
    options = tuple(product(alternatives,(4,5,8,9),(4,7)))
    count = 0
    for events in product(options,repeat=3):
        eligible = [value for key,tick,value in events if key == NEW and tick in (5,8)]
        first = next(iter(eligible),None)
        check(replay(events)[0],first)
        count += 1
    print(f'PASS fixed=8 independent={count} synthetic_only no_execution')


if __name__=='__main__':
    main()
