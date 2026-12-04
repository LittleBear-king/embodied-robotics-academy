from itertools import product

def review(subject, result, authority, scope, covered):
    receipt = 'UNKNOWN' if result is None else 'YES' if result == ('MATCH', subject) else 'NO'
    gates = (receipt, authority, scope, covered)
    if any(x not in ('YES','NO','UNKNOWN') for x in gates):
        return ('INVALID',)
    return ('DENY' if 'NO' in gates else 'UNPROVEN' if 'UNKNOWN' in gates else 'PAPER_EVIDENCED', *gates)

def check(got, want):
    if got != want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    subject = ('card-7','session-2')
    yes = ('MATCH', subject)
    fixtures = (
        ((yes,'YES','YES','YES'), ('PAPER_EVIDENCED','YES','YES','YES','YES')),
        ((yes,'NO','YES','YES'), ('DENY','YES','NO','YES','YES')),
        ((yes,'YES','NO','YES'), ('DENY','YES','YES','NO','YES')),
        ((yes,'YES','UNKNOWN','YES'), ('UNPROVEN','YES','YES','UNKNOWN','YES')),
        ((yes,'YES','YES','NO'), ('DENY','YES','YES','YES','NO')),
        ((None,'YES','YES','YES'), ('UNPROVEN','UNKNOWN','YES','YES','YES')),
        ((('MATCH',('card-7','session-1')),'YES','YES','YES'), ('DENY','NO','YES','YES','YES')),
        ((('MATCH',('card-8','session-2')),'YES','YES','YES'), ('DENY','NO','YES','YES','YES')),
        ((('MISMATCH',subject),'YES','YES','UNKNOWN'), ('DENY','NO','YES','YES','UNKNOWN')),
        ((yes,'PASS','YES','YES'), ('INVALID',)),
    )
    for args,want in fixtures:
        check(review(subject,*args),want)
    count = 0
    for r, a, s, c in product(range(3), repeat=4):
        labels = ('NO','UNKNOWN','YES')
        evidence = (('MISMATCH',subject),None,yes)[r]
        want = (('DENY','UNPROVEN','PAPER_EVIDENCED')[min(r,a,s,c)],*(labels[i] for i in (r,a,s,c)))
        check(review(subject,evidence,labels[a],labels[s],labels[c]), want)
        count += 1
    print(f'PASS fixed={len(fixtures)} independent={count} synthetic_only')

if __name__ == '__main__':
    main()
