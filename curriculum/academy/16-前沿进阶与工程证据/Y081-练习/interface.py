"""Paper timing of a label-reading exercise. No clocks, input, devices or network."""
from itertools import product

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def formula(bounds,linked=True,one_clock=True):
    if not linked:
        return 'IDENTITY',None
    if not one_clock:
        return 'CLOCK',None
    earliest=bounds[0][0]
    for lo,hi in bounds:
        if lo>hi:
            return 'FORMAT',None
        earliest=max(earliest,lo)
        if earliest>hi:
            return 'NO_ORDERED_WORLD',None
    return 'PAPER_SPAN',(max(0,max(x[0] for x in bounds)-
                           min(x[1] for x in bounds)),
                         bounds[-1][1]-bounds[0][0])

def worlds(bounds):
    deltas={p[-1]-p[0] for p in product(*(range(lo,hi+1) for lo,hi in bounds))
            if all(a<=b for a,b in zip(p,p[1:]))}
    return ('PAPER_SPAN',(min(deltas),max(deltas))) if deltas else ('NO_ORDERED_WORLD',None)

def main():
    sample=((0,1),(3,6),(7,9),(11,13))
    must(formula(sample)==('PAPER_SPAN',(10,13)),'direct')
    edges=tuple((c-b,d-a) for (a,b),(c,d) in zip(sample,sample[1:]))
    must(tuple(map(sum,zip(*edges)))==(5,18),'marginal sum')
    must(formula(sample,linked=False)==('IDENTITY',None),'identity')
    must(formula(sample,one_clock=False)==('CLOCK',None),'clock')
    must(formula(((1,0),(3,3)))==('FORMAT',None),'format')
    limits=tuple((a,b) for a in range(4) for b in range(a,4))
    cases=0
    for path in product(limits,repeat=4):
        must(formula(path)==worlds(path),path)
        cases+=1
    must(cases==10000,cases)
    print('paper source-to-feedback=[10,13]; unlinked marginal sums=[5,18]')
    print('identity and clock are required; unknown is not zero')
    print(f'independent ordered-world checks={cases}')

if __name__=='__main__':
    main()
