from itertools import product
NOW, WINDOW = 10, 3
def scan(rows):
    record = None
    duplicates = 0
    for g, key, source, arrival, value in rows:
        if g != 4 or arrival > NOW:
            continue
        if source > arrival:
            return 'invalid-time', None, None
        if record is not None:
            old, t, v = record
            if key < old:
                return 'regressed', None, None
            if key == old:
                if (t,v) != (source,value):
                    return 'conflict', None, None
                duplicates += 1
                continue
        record = (key, source, value)
    if record is None:
        return 'empty', None, duplicates
    age = NOW - record[1]
    return ('fresh' if age <= WINDOW else 'stale'), age, duplicates

def math_model(rows):
    admitted = [(k,s,a,v) for g,k,s,a,v in rows if g == 4 and a <= 10]
    errors = [(i,0,'invalid-time') for i,(_,s,a,_) in enumerate(admitted) if s > a]
    duplicates = 0
    for i, (prev, cur) in enumerate(zip(admitted, admitted[1:]), 1):
        k,s,_,v = prev
        n,t,_,w = cur
        if n < k:
            errors.append((i,1,'regressed'))
        if n == k:
            if (s,v) != (t,w):
                errors.append((i,2,'conflict'))
            else:
                duplicates += 1
    if errors:
        return min(errors)[2], None, None
    if not admitted:
        return 'empty', None, 0
    stamp = admitted[-1][1]
    return ('fresh' if stamp >= 7 else 'stale'), 10-stamp, duplicates

def check(rows, expected=None):
    a, b = scan(rows), math_model(rows)
    if a != b or (expected is not None and a != expected):
        raise RuntimeError((rows,a,b,expected))
    return a

def report():
    old = (4,1,6,6,42)
    retry = (4,1,6,10,42)
    renewal = (4,2,9,10,42)
    exact = (4,1,7,10,42)
    resourced = (4,1,9,10,42)
    modified = (4,1,6,10,43)
    late = (4,2,10,11,42)
    foreign = (3,2,9,10,42)
    impossible = (4,2,10,9,42)
    cases = [
        ((), ('empty',None,0)),
        ((old,retry), ('stale',4,1)),
        ((old,retry,renewal), ('fresh',1,1)),
        ((exact,), ('fresh',3,0)),
        ((old,resourced), ('conflict',None,None)),
        ((old,modified), ('conflict',None,None)),
        ((old,late), ('stale',4,0)),
        ((foreign,), ('empty',None,0)),
        ((impossible,), ('invalid-time',None,None)),
        ((renewal,retry), ('regressed',None,None)),
        ((renewal,(4,3,6,10,42)), ('stale',4,0)),
    ]
    for i,(rows,want) in enumerate(cases,1):
        print(i,*check(rows,want))
    pool = (old,retry,renewal,exact,resourced,modified,late,foreign,impossible)
    count = 0
    for n in range(6):
        for rows in product(pool,repeat=n):
            check(rows)
            count += 1
    print('exhaustive',count)

if __name__ == '__main__':
    report()
