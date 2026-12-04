"""Offline abstract work items. No interfaces, clock, external inputs, or devices."""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Item:
    name: str
    at: int
    size: int
    due: int

ITEMS = (Item('a', 0, 5, 2), Item('b', 1, 7, 2),
         Item('c', 2, 3, 3), Item('d', 3, 4, 4))
POLLS = tuple(range(7))
CAP = 2
MEM = 32
FIXED = 8

def replay(items, batch, lag, polls=POLLS):
    # Same tick: release, then offer, then poll, then publish.
    waiting, held, out, dropped = [], {}, {}, {}
    charged = peak = calls = empty = 0
    for tick in polls:
        held = {k: end for k, end in held.items() if end > tick}
        for x in items:
            if x.at == tick:
                if len(held) == CAP:
                    dropped[x.name] = 'capacity'
                else:
                    waiting.append(x)
                    held[x.name] = tick + 100  # explicitly unresolved
        peak = max(peak, len(held))
        if tick % 2 == 0:
            calls += 1
            if not waiting:
                empty += 1
            selected, waiting = waiting[:batch], waiting[batch:]
            for x in selected:
                held[x.name] = tick + lag + 1
                out[x.name] = (tick, tick + lag, tick + lag <= x.due)
                charged += x.size
    return tuple(out.items()), tuple(dropped), tuple(x.name for x in waiting), peak, calls, empty, charged

def independent(items, batch, lag):
    # Allocate each accepted item to earliest free reservation in an offline calendar.
    accepted, completed, reject, waiting = [], [], [], []
    slots = {t: batch for t in (0, 2, 4, 6)}
    used = set()
    for x in items:
        if sum(t0 <= x.at <= t1 for t0, t1 in accepted) >= CAP:
            reject.append(x.name)
            continue
        date = next((t for t in slots if t >= x.at and slots[t]), None)
        if date is None:
            waiting.append(x.name)
            accepted.append((x.at, 100))
        else:
            slots[date] -= 1
            used.add(date)
            accepted.append((x.at, date + lag))
            completed.append((date, x))
    peak = max(sum(a <= t <= b for a, b in accepted) for t in POLLS)
    done = tuple((x.name, (t, t+lag, t+lag<=x.due)) for t, x in completed)
    return done, tuple(reject), tuple(waiting), peak, 4, 4-len(used), sum(x.size for t, x in completed)

def review(records):
    # Four independent evidence gates; no side effects beyond return codes.
    if records.get('observed_generation') != records.get('expected_generation'):
        return 'WRONG_GENERATION'
    if 'reported' not in records or records.get('supports') is not True:
        return 'UNKNOWN'
    if records['budget'] < FIXED + CAP * records['stride']:
        return 'RESOURCE'
    if records['reported'] != records['expected']:
        return 'CONFLICT'
    return 'MODEL_MATCH'

def check(label, actual, wanted):
    if actual != wanted:
        raise SystemExit(f'{label}: {actual!r} != {wanted!r}')

def main():
    a = replay(ITEMS, 2, 0)
    b = replay(ITEMS, 2, 1)
    fixed = [
        ('reference', a, ((('a',(0,0,True)),('b',(2,2,True)),
            ('c',(2,2,True)),('d',(4,4,True))),(),(),2,4,1,19)),
        ('retained', b, ((('a',(0,1,True)),('b',(2,3,False)),
            ('c',(2,3,True))),('d',),(),2,4,2,15)),
        ('capacity-exact', review(dict(expected_generation=1, observed_generation=1,
            reported=0, supports=True, budget=MEM, stride=12, expected=0)), 'MODEL_MATCH'),
        ('one-short', review(dict(expected_generation=1, observed_generation=1,
            reported=0, supports=True, budget=MEM-1, stride=12, expected=0)), 'RESOURCE'),
        ('not-supported-zero', review(dict(expected_generation=1, observed_generation=1,
            reported=0, supports=False, budget=MEM, stride=12, expected=0)), 'UNKNOWN'),
        ('generation', review(dict(expected_generation=2, observed_generation=1,
            reported=0, supports=True, budget=MEM, stride=12, expected=0)), 'WRONG_GENERATION'),
        ('conflict', review(dict(expected_generation=1, observed_generation=1,
            reported=0, supports=True, budget=MEM, stride=12, expected=1)), 'CONFLICT'),
        ('missing', review(dict(expected_generation=1, observed_generation=1,
            supports=True, budget=MEM, stride=12, expected=1)), 'UNKNOWN'),
    ]
    for case in fixed:
        check(*case)
    grid = 0
    for times in product(range(5), repeat=4):
        for batch, lag in product((1,2), (0,1,2)):
            case = tuple(sorted((Item(name, t, i+1, t+2)
                for i,(name,t) in enumerate(zip('abcd', times))), key=lambda x:x.at))
            check((times,batch,lag), replay(case,batch,lag), independent(case,batch,lag))
            grid += 1
    print('LN040 synthetic stage baseline')
    print(f'fixed={len(fixed)} reservation_grid={grid}')
    print('same offers=4 byte_demand=19; memory=8+2*12=32')
    print('baseline: complete=4 ontime=4 refused=0 peak=2 empty_poll=1 work_bytes=19')
    print('retained: complete=3 ontime=2 refused=1 peak=2 empty_poll=2 work_bytes=15')
    print('unsupported_zero=UNKNOWN; stale_generation=WRONG_GENERATION')

if __name__ == '__main__':
    main()
