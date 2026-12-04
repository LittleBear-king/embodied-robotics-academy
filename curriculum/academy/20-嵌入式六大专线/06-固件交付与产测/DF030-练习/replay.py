from itertools import permutations, product

def replay(gates, records, old, view):
    if len(gates) != 6 or any(x not in ('YES', 'NO', 'UNKNOWN') for x in gates):
        return ('INVALID', None)
    if 'NO' in gates:
        return ('DENY', None)
    if 'UNKNOWN' in gates:
        return ('UNPROVEN', None)
    end = 8
    seen_health = False
    previous = (4, -1)
    for tick, ordinal, generation, kind in records:
        now = (tick, ordinal)
        if now <= previous or kind not in ('HEALTH', 'CONFIRM', 'RESET'):
            return ('INVALID', None)
        previous = now
    for tick, _, generation, kind in records:
        if tick >= end:
            break
        if generation != 2:
            continue
        if kind == 'RESET':
            end = tick
            break
        if kind == 'HEALTH':
            seen_health = True
        if kind == 'CONFIRM' and seen_health:
            return ('CONFIRMED', 'NEW+V2')
    if old == 'NO' or view == 'NO':
        return ('NO_DECLARED_RETURN', end)
    if old == 'UNKNOWN' or view == 'UNKNOWN':
        return ('RETURN_UNPROVEN', end)
    return ('RETURN', end)

def check(got, want):
    if got != want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    yes = ('YES',) * 6
    h, c, r = (5,0,2,'HEALTH'), (6,0,2,'CONFIRM'), (5,1,2,'RESET')
    fixed = [
        (yes, (h,c), 'YES','YES', ('CONFIRMED','NEW+V2')),
        (yes, (h,r,c), 'YES','YES', ('RETURN',5)),
        (yes, ((5,0,1,'HEALTH'),c), 'YES','YES', ('RETURN',8)),
        (yes, (h,(8,0,2,'CONFIRM')), 'YES','YES', ('RETURN',8)),
        (yes, (h,), 'YES','NO', ('NO_DECLARED_RETURN',8)),
        (yes, (h,), 'UNKNOWN','YES', ('RETURN_UNPROVEN',8)),
        (yes, (c,h), 'YES','YES', ('INVALID',None)),
        (yes, (h,h), 'YES','YES', ('INVALID',None)),
        (('NO','UNKNOWN')+yes[2:], (), 'YES','YES', ('DENY',None)),
        (('UNKNOWN',)+yes[1:], (), 'YES','YES', ('UNPROVEN',None)),
    ]
    for gates, rows, old, view, want in fixed:
        check(replay(gates, rows, old, view), want)
    n = 0
    flags = ('YES','NO','UNKNOWN')
    for order, ticks, gens, old, view in product(permutations(('HEALTH','CONFIRM','RESET')), ((4,4,4),(4,5,7),(5,7,8),(8,8,8)), product((1,2), repeat=3), flags, flags):
        rows = tuple((tick,i,gen,kind) for i,(tick,gen,kind) in enumerate(zip(ticks,gens,order)))
        coords = {kind: (tick,i) for tick,i,gen,kind in rows if gen == 2 and tick < 8}
        stop = coords.get('RESET',(8,-1))
        if 'HEALTH' in coords and 'CONFIRM' in coords and coords['HEALTH'] < coords['CONFIRM'] < stop:
            want = ('CONFIRMED','NEW+V2')
        else:
            choice = {0:'NO_DECLARED_RETURN',1:'RETURN_UNPROVEN',2:'RETURN'}
            score = {'NO':0,'UNKNOWN':1,'YES':2}
            want = (choice[min(score[old],score[view])], stop[0])
        check(replay(yes,rows,old,view),want)
        n += 1
    print(f'PASS fixed={len(fixed)} independent={n} synthetic_only')

if __name__ == '__main__':
    main()
