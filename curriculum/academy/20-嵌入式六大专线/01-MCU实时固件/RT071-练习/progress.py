from itertools import product

H, A = 2, 3
def tree(now, hb, records):
    life = 'absent' if hb is None else 'up' if now-hb <= H else 'expired'
    prev = None
    for key, source in records:
        if source > now:
            return life, 'future'
        if prev is None or key > prev[0]:
            prev = (key, source)
        elif key != prev[0]:
            return life, 'regressed'
        elif source != prev[1]:
            return life, 'conflict'
    evidence = 'empty' if prev is None else 'fresh' if now-prev[1] <= A else 'stale'
    moved = len({key for key, _ in records}) > 1
    return life, evidence, moved

def compare(now, hb, records):
    life = 'absent' if hb is None else ('up' if hb >= now-H else 'expired')
    if not records:
        return life, 'empty', False
    reasons = []
    for i, (key, t) in enumerate(records):
        if t > now:
            reasons.append((i,0,'future'))
        if i:
            old, old_t = records[i-1]
            if old > key:
                reasons.append((i,1,'regressed'))
            if old == key and old_t != t:
                reasons.append((i,2,'conflict'))
    if reasons:
        return life, min(reasons)[2]
    return life, ('fresh' if records[-1][1] >= now-A else 'stale'), (
        records[-1][0] > records[0][0])

def check(got, want):
    if got != want:
        raise RuntimeError((got,want))

def report():
    cases = [
        (None, [], ('absent','empty',False)),
        (10, [(1,6),(1,6)], ('up','stale',False)),
        (8, [(1,7),(1,7)], ('up','fresh',False)),
        (7, [(2,6),(4,8)], ('expired','fresh',True)),
        (10, [(4,9),(4,10)], ('up','conflict')),
        (10, [(4,9),(3,10)], ('up','regressed')),
        (10, [(4,11)], ('up','future')),
        (10, [(4,6),(5,6)], ('up','stale',True)),
        (10, [(4,9),(5,8)], ('up','fresh',True)),
    ]
    for i, (hb, rows, expected) in enumerate(cases,1):
        check(tree(10,hb,rows),expected)
        check(compare(10,hb,rows),expected)
        print(i,*expected)
    values = list(product(range(3),range(6,12)))
    count = 0
    for n in range(5):
        for rows in product(values, repeat=n):
            for hb in (None,7,8,10):
                check(tree(10,hb,rows),compare(10,hb,rows))
                count += 1
    print('exhaustive',count)

if __name__ == '__main__':
    report()
