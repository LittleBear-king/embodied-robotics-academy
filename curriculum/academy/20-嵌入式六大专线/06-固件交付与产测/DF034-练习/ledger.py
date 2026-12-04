from itertools import product

def ledger(rows):
    values = [set() for _ in range(3)]
    repeated = foreign = invalid = 0
    for key, slot, colour in rows:
        if key != 'A2':
            foreign += 1
        elif type(slot) is not int or not 0 <= slot < 3 or colour not in ('jade','sand'):
            invalid += 1
        elif colour in values[slot]:
            repeated += 1
        else:
            values[slot].add(colour)
    missing = tuple(i for i, v in enumerate(values) if not v)
    conflict = tuple(i for i, v in enumerate(values) if len(v) > 1)
    return ('CONFLICT' if conflict else 'GAP' if missing else 'COVERED',missing,conflict,repeated,foreign,invalid)

def check(got, want):
    if got != want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    a,b,c = [('A2',i,'jade') for i in range(3)]
    d = ('A2',1,'sand')
    fixed = (
        ((), ('GAP',(0,1,2),(),0,0,0)),
        ((a,b,c), ('COVERED',(),(),0,0,0)),
        ((c,b,a), ('COVERED',(),(),0,0,0)),
        ((a,a,c), ('GAP',(1,),(),1,0,0)),
        ((a,b,d,c), ('CONFLICT',(),(1,),0,0,0)),
        ((a,b,d), ('CONFLICT',(2,),(1,),0,0,0)),
        ((a,('A1',1,'jade'),c), ('GAP',(1,),(),0,1,0)),
        ((a,('A2',3,'jade'),c), ('GAP',(1,),(),0,0,1)),
        ((a,('A2',True,'jade'),c), ('GAP',(1,),(),0,0,1)),
        ((a,b,d,b,d,c), ('CONFLICT',(),(1,),2,0,0)),
    )
    for rows,want in fixed:
        check(ledger(rows),want)
    alphabet = (a,b,c,d,('A1',1,'jade'),('A2',3,'jade'))
    count = 0
    for rows in product(alphabet, repeat=4):
        freq = tuple(rows.count(item) for item in alphabet)
        a,b,c,d,f,e = freq
        missing = tuple(i for i,n in enumerate((a,b+d,c)) if n==0)
        conflict = (1,) if b*d else ()
        distinct = sum(n>0 for n in freq[:4])
        want = ('CONFLICT' if b*d else 'GAP' if missing else 'COVERED',missing,conflict,4-f-e-distinct,f,e)
        check(ledger(rows),want)
        count += 1
    print(f'PASS fixed={len(fixed)} independent={count} synthetic_only')

if __name__ == '__main__':
    main()
