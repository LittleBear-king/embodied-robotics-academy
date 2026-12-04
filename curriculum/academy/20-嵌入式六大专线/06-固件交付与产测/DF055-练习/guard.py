from itertools import product

def decide(observed, errors, specification):
    if errors is None:
        return ('UNPROVEN',None)
    a,b=errors
    low,high=specification
    if a>b or low>high:
        return ('INVALID',None)
    lo,hi=observed-b,observed-a
    if low<=lo<=hi<=high:
        return ('PAPER_ACCEPT',(lo,hi))
    if lo>high or hi<low:
        return ('PAPER_REJECT',(lo,hi))
    return ('UNPROVEN',(lo,hi))

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    cases=(
        ((3,(-1,2),(0,5)),('PAPER_ACCEPT',(1,4))),
        ((2,(-1,2),(0,5)),('PAPER_ACCEPT',(0,3))),
        ((1,(-1,2),(0,5)),('UNPROVEN',(-1,2))),
        ((5,(-1,2),(0,5)),('UNPROVEN',(3,6))),
        ((7,(-1,2),(0,5)),('UNPROVEN',(5,8))),
        ((8,(-1,2),(0,5)),('PAPER_REJECT',(6,9))),
        ((-2,(-1,2),(0,5)),('PAPER_REJECT',(-4,-1))),
        ((3,None,(0,5)),('UNPROVEN',None)),
        ((3,(2,1),(0,5)),('INVALID',None)),
        ((2,(-4,3),(0,5)),('UNPROVEN',(-1,6))),
    )
    for args,want in cases:
        check(decide(*args),want)
    bounds=tuple((l,h) for l in range(-2,3) for h in range(l,3))
    n=0
    for measured,err,spec in product(range(-4,5),bounds,bounds):
        permitted=set(range(spec[0],spec[1]+1))
        values={v for v in range(-6,7) if measured-v in range(err[0],err[1]+1)}
        common=values&permitted
        label='PAPER_REJECT' if not common else 'PAPER_ACCEPT' if common==values else 'UNPROVEN'
        check(decide(measured,err,spec),(label,(min(values),max(values))))
        n+=1
    print(f'PASS fixed={len(cases)} independent={n} synthetic_only')
if __name__=='__main__':
    main()
