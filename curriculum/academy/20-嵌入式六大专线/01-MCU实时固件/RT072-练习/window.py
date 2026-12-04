from itertools import product

ROLES = ('read', 'compute', 'publish')
GEN, LO, HI, DECIDE, MAX_AGE = 4, 10, 14, 16, 3

def scan(rows):
    result = []
    for role in ROLES:
        seen = set()
        for r, g, witness, arrive, state in rows:
            if r == role and g == GEN and LO <= witness < HI and witness <= arrive <= DECIDE:
                seen.add((witness, state))
        if not seen:
            result.append('missing')
        elif len(seen) > 1:
            result.append('conflict')
        else:
            witness, state = next(iter(seen))
            if state != 'ok':
                result.append(state)
            else:
                result.append('ready' if DECIDE - witness <= MAX_AGE else 'stale')
    return tuple(result), result == ['ready'] * len(ROLES)

def crosscheck(rows):
    universe = {(r, t, s) for r,g,t,a,s in rows
                if g == 4 and t in range(10,14) and a in range(t,17)}
    groups = {r: {(t,s) for rr,t,s in universe if rr == r} for r in ROLES}
    buckets = {r:value for r,value in (
        (r,'missing') if not members else
        (r,'conflict') if len(members) != 1 else
        (r,next(iter(members))[1]) if next(iter(members))[1] != 'ok' else
        (r,'ready' if members == {(13,'ok')} else 'stale')
        for r,members in groups.items())}
    full = all(groups[r] == {(13,'ok')} for r in ROLES)
    return tuple(buckets[r] for r in ROLES), full

def check(rows, expected=None):
    got = scan(rows)
    alt = crosscheck(rows)
    if got != alt or (expected is not None and got != expected):
        raise RuntimeError((rows,got,alt,expected))
    return got

def report():
    board = tuple((r,4,13,16,'ok') for r in ROLES)
    old = ('read',3,13,13,'ok')
    stale = ('read',4,12,16,'ok')
    outside = ('read',4,14,14,'ok')
    delayed = ('read',4,13,17,'ok')
    impossible = ('read',4,13,12,'ok')
    bad = ('read',4,13,13,'failed')
    unk = ('read',4,13,13,'unknown')
    dup = ('read',4,13,13,'ok')
    cases = [
        (board, (('ready','ready','ready'), True)),
        ((old,) + board[1:], (('missing','ready','ready'), False)),
        ((stale,) + board[1:], (('stale','ready','ready'), False)),
        ((outside,) + board[1:], (('missing','ready','ready'), False)),
        ((delayed,) + board[1:], (('missing','ready','ready'), False)),
        ((impossible,) + board[1:], (('missing','ready','ready'), False)),
        ((bad,) + board[1:], (('failed','ready','ready'), False)),
        ((unk,) + board[1:], (('unknown','ready','ready'), False)),
        ((dup,) + board, (('ready','ready','ready'), True)),
        ((bad,) + board, (('conflict','ready','ready'), False)),
        ((stale,) + board, (('conflict','ready','ready'), False)),
        ((dup,)*3, (('ready','missing','missing'), False)),
        (board[1:], (('missing','ready','ready'), False)),
        ((('read',4,10,10,'ok'),)+board[1:], (('stale','ready','ready'), False)),
        ((('extra',4,13,13,'ok'),)+board, (('ready','ready','ready'), True)),
    ]
    for i,(rows,expected) in enumerate(cases,1):
        print(i,*check(rows,expected))
    pool = board + (old,stale,outside,delayed,impossible,bad,unk,dup)
    count = 0
    for size in range(6):
        for rows in product(pool,repeat=size):
            answer = check(rows)
            if check(rows[::-1]) != answer:
                raise RuntimeError(('order',rows))
            count += 1
    print('exhaustive',count,'plus reversed-order replay')

if __name__ == '__main__':
    report()
