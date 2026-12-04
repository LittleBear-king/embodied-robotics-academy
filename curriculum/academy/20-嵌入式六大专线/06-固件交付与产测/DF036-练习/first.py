from itertools import permutations, product

def classify(rows):
    state, first = 'UNMARKED', None
    last = -1
    for order, generation, event in rows:
        if type(order) is not int or order <= last or event not in ('PENDING','ENTER','CONFIRM','RESET'):
            return ('INVALID', None)
        last = order
    for order, generation, event in rows:
        if generation != 2:
            continue
        if event == 'PENDING' and state == 'UNMARKED':
            state = 'PENDING'
        elif event == 'ENTER' and state == 'PENDING':
            state, first = 'ENTERED', order
        elif event == 'CONFIRM' and state == 'ENTERED':
            state = 'CONFIRMED'
        elif event == 'RESET' and state in ('PENDING','ENTERED'):
            state = 'CLOSED_UNCONFIRMED'
    return (state,first)

def check(got,want):
    if got != want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    p,e,c,r = ((i,2,k) for i,k in enumerate(('PENDING','ENTER','CONFIRM','RESET')))
    fixtures = (
        ((), ('UNMARKED',None)),
        ((p,), ('PENDING',None)),
        ((p,e), ('ENTERED',1)),
        ((p,e,c), ('CONFIRMED',1)),
        ((p,e,r), ('CLOSED_UNCONFIRMED',1)),
        ((p,r), ('CLOSED_UNCONFIRMED',None)),
        ((p,e,(2,1,'CONFIRM')), ('ENTERED',1)),
        ((p,(1,2,'CONFIRM'),(2,2,'ENTER')), ('ENTERED',2)),
        ((p,e,c,r), ('CONFIRMED',1)),
        ((p,p), ('INVALID',None)),
        ((e,p), ('INVALID',None)),
        ((p,e,r,(4,2,'ENTER'),(5,2,'CONFIRM')), ('CLOSED_UNCONFIRMED',1)),
    )
    for rows,want in fixtures:
        check(classify(rows),want)
    n = 0
    kinds = ('PENDING','ENTER','CONFIRM','RESET')
    for order, gens in product(permutations(kinds), product((1,2), repeat=4)):
        rows = tuple((i,g,k) for i,(g,k) in enumerate(zip(gens,order)))
        coords = {k:i for i,g,k in rows if g==2}
        p,e,c,r = (coords.get(k,5) for k in kinds)
        if r < p:
            r = 5
        started = e if p<e<r and e<5 else None
        closed = p<r<5
        confirmed = started is not None and e<c<r and c<5
        want = ('CONFIRMED' if confirmed else 'CLOSED_UNCONFIRMED' if closed else 'ENTERED' if started is not None else 'PENDING' if p<5 else 'UNMARKED',started)
        check(classify(rows),want)
        n += 1
    print(f'PASS fixed={len(fixtures)} independent={n} synthetic_only')

if __name__ == '__main__':
    main()
