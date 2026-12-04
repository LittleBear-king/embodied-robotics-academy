from itertools import product

def review(observed, receipts, sealed):
    n = len(observed)
    if len(receipts) != n or any(x not in ('ABSENT','PARTIAL','EXACT') for x in observed) or any(type(x) is not bool for x in (*receipts,sealed)):
        return ('INVALID',)
    conflict = tuple(i for i in range(n) if receipts[i] and observed[i] != 'EXACT')
    pending = tuple(i for i in range(n) if not receipts[i] or observed[i] != 'EXACT')
    if conflict or (sealed and pending):
        return ('HOLD',pending,conflict)
    if pending:
        return ('REVIEW_PAGES',pending,conflict)
    return ('PAPER_FINAL' if sealed else 'NEED_SEAL',pending,conflict)

def expect(got, want):
    if got != want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    states = ('ABSENT','PARTIAL','EXACT')
    exact = ('EXACT',)*3
    fixtures = (
        (('ABSENT',)*3,(False,)*3,False,('REVIEW_PAGES',(0,1,2),())),
        (('EXACT','PARTIAL','ABSENT'),(True,False,False),False,('REVIEW_PAGES',(1,2),())),
        (('EXACT','PARTIAL','ABSENT'),(True,True,False),False,('HOLD',(1,2),(1,))),
        (exact,(True,True,False),False,('REVIEW_PAGES',(2,),())),
        (exact,(True,)*3,False,('NEED_SEAL',(),())),
        (exact,(True,)*3,True,('PAPER_FINAL',(),())),
        (exact,(True,True,False),True,('HOLD',(2,),())),
        (exact,(True,True,1),False,('INVALID',)),
    )
    for x,y,z,w in fixtures:
        expect(review(x,y,z),w)
    cuts = 0
    for page in range(3):
        for phase in range(4):
            obs = ('EXACT',)*page + (states[min(phase,2)],)+('ABSENT',)*(2-page)
            receipts = (True,)*page+(phase==3,)+(False,)*(2-page)
            prefix = page+(phase==3)
            want = ('REVIEW_PAGES',tuple(range(prefix,3)),()) if prefix<3 else ('NEED_SEAL',(),())
            expect(review(obs,receipts,False),want)
            cuts += 1
    n = 0
    universe = {0,1,2}
    for codes, bits, seal in product(product(range(3),repeat=3),product((False,True),repeat=3),(False,True)):
        exact_set = {i for i,c in enumerate(codes) if c==2}
        claims = {i for i,b in enumerate(bits) if b}
        bad = claims-exact_set
        lacking = universe-(claims&exact_set)
        label = 'HOLD' if bad or seal and lacking else 'REVIEW_PAGES' if lacking else 'PAPER_FINAL' if seal else 'NEED_SEAL'
        expect(review(tuple(states[c] for c in codes),bits,seal),(label,tuple(sorted(lacking)),tuple(sorted(bad))))
        n += 1
    print(f'PASS fixed={len(fixtures)} cuts={cuts} independent={n} synthetic_only')

if __name__ == '__main__':
    main()
