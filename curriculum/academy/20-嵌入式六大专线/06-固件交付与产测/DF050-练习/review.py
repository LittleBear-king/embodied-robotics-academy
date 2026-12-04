from itertools import product
TOPICS=('MAP','GEOMETRY','IDENTITY','GATE','NETS','SOFTWARE','RETRY','PROMPT','RAW')
AXES=('CONTACT','POWER')
PENDING='UNVERIFIED'
UNVERIFIED=tuple((axis,PENDING) for axis in AXES)

def review(rows):
    seen=set()
    for key, topic, kind in rows:
        if key!='PAPER2':
            continue
        if topic not in TOPICS+AXES or kind!='PAPER':
            return 'INPUT_REJECTED',UNVERIFIED
        seen.add(topic)
    return ('PAPER_REVIEWABLE' if all(t in seen for t in TOPICS) else 'PAPER_INCOMPLETE',
            UNVERIFIED)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    full=tuple(('PAPER2',k,'PAPER') for k in TOPICS)
    cases=(
        ((),('PAPER_INCOMPLETE',UNVERIFIED)),
        (full,('PAPER_REVIEWABLE',UNVERIFIED)),
        (full[:-1]+(full[0],),('PAPER_INCOMPLETE',UNVERIFIED)),
        (full[:-1]+(('PAPER1','RAW','PAPER'),),('PAPER_INCOMPLETE',UNVERIFIED)),
        (full+(('PAPER2','CONTACT','PAPER'),),('PAPER_REVIEWABLE',UNVERIFIED)),
        (full+(('PAPER2','POWER','PAPER'),),('PAPER_REVIEWABLE',UNVERIFIED)),
        (full+(('PAPER2','POWER','RELEASED'),),('INPUT_REJECTED',UNVERIFIED)),
    )
    for rows,want in cases:
        check(review(rows),want)
    n=0
    for mask,c,p in product(range(512),range(2),range(2)):
        rows=tuple((('PAPER1','PAPER2')[(mask>>i)&1], k,'PAPER') for i,k in enumerate(TOPICS))
        rows+=(('PAPER2','CONTACT','PAPER'),)*c+(('PAPER2','POWER','PAPER'),)*p
        check(review(rows),(('PAPER_INCOMPLETE','PAPER_REVIEWABLE')[mask==511],UNVERIFIED))
        n+=1
    print(f'PASS fixed={len(cases)} independent={n} CONTACT={PENDING} POWER={PENDING}')

if __name__=='__main__':
    main()
