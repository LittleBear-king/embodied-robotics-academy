from itertools import product


def summarize(traces):
    count=len(traces)
    first=final=unknown=attempted=pass_attempts=0
    for events, release in traces:
        if not events or events[0] not in ('P','F') or any(e not in ('P','F') for e in events):
            raise ValueError('invalid attempt history')
        if release not in ('G','R','?') or (release=='G' and 'P' not in events):
            raise ValueError('invalid release state')
        first += events[0]=='P'
        final += release=='G'
        unknown += release=='?'
        attempted += len(events)
        pass_attempts += events.count('P')
    return (first,count),(final,count),(final,final+unknown,count),(pass_attempts,attempted)


def check(actual,expected):
    if actual!=expected:
        raise RuntimeError((actual,expected))


def main():
    route = (('P','G'),('FFP','G'),('FF','R'),('FP','?'))
    check(summarize(route),((1,4),(2,4),(2,3,4),(3,8)))
    check(summarize((('P','G'),('FP','G'))),((1,2),(2,2),(2,2,2),(2,3)))
    check(summarize((('P','G'),('FFFP','G'))),((1,2),(2,2),(2,2,2),(2,5)))
    check(summarize((('P','?'),)),((1,1),(0,1),(0,1,1),(1,1)))
    check(summarize((('P','R'),)),((1,1),(0,1),(0,0,1),(1,1)))
    check(summarize(()),((0,0),(0,0),(0,0,0),(0,0)))
    labels=(
        ('P','G',(1,1,0,1,1)),('FP','G',(0,1,0,1,2)),
        ('F','R',(0,0,0,0,1)),('FF','R',(0,0,0,0,2)),
        ('FP','?', (0,0,1,1,2)),('P','R',(1,0,0,1,1)),
    )
    total=0
    for a,b,c in product(labels,repeat=3):
        f,g,u,p,n=map(sum,zip(a[2],b[2],c[2]))
        check(summarize(tuple(x[:2] for x in (a,b,c))),
              ((f,3),(g,3),(g,g+u,3),(p,n)))
        total+=1
    print(f'PASS fixed=6 independent={total} synthetic_only')


if __name__=='__main__':
    main()
