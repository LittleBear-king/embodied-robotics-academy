"""Exact integer audit for fictional stationery inventory."""
from itertools import accumulate, product

def by_row(rows, opening):
    amount = list(opening)
    trace = [tuple(amount)]
    for key, delta in rows:
        amount[key] += delta
        trace.append(tuple(amount))
    return tuple(trace)

def by_column(rows, opening):
    return tuple(zip(*(accumulate(tuple(d if key == col else 0 for key, d in rows),
                                  initial=start)
                       for col, start in enumerate(opening))))

def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a,b)):
        if x != y:
            return (i, x, y)
    n = min(len(a),len(b))
    if len(a) != len(b):
        return (n, a[n] if n < len(a) else None, b[n] if n < len(b) else None)
    return None

def require(ok):
    if not ok:
        raise RuntimeError('WM013 fictional ledger counterexample failed')

def main():
    rows = tuple(product(range(2),(-1,0,1)))
    count = 0
    for n in range(5):
        for choices in product(rows, repeat=n):
            for opening in product((0,2),repeat=2):
                ref=by_row(choices,opening)
                require(ref == by_column(choices,opening))
                require(ref[-1] == by_row(choices[::-1],opening)[-1])
                count+=1
    intro=(2,2)
    a=by_row(((0,1),(0,-1)),intro)
    b=by_row(((0,-1),(0,1)),intro)
    c=by_row(((1,1),(0,-1)),intro)
    require(a[-1] == b[-1] and first_diff(a,b) == (1,(3,2),(1,2)))
    require(sum(c[-1]) == sum(a[-1]) and first_diff(a,c) == (1,(3,2),(2,3)))
    require(first_diff(a,a+((2,2),)) == (3,None,(2,2)))
    require(first_diff(a,by_row(((0,1),(0,-1)),(4,2))) == (0,(2,2),(4,2)))
    require(first_diff(a,by_row(((0,1),(0,-1)),intro)) is None)
    print('finite exact row-column comparisons:',count)
    print('same last vector, first mismatch:',first_diff(a,b))
    print('same final total, different vector:',a[-1],c[-1])
    print('extra zero-change row and shifted opening detected')
if __name__ == '__main__':
    main()
