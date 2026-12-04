from itertools import product
PATH=(('OBS','GAUGE'),('GAUGE','REF'),('REF','ANCHOR'))

def review(items,tick):
    total=0
    for left,right in PATH:
        candidates=[r for r in items if r[:2]==(left,right)]
        if not candidates:
            return ('UNPROVEN',left,None)
        if len(set(candidates))!=1:
            return ('CONFLICT',left,None)
        _,_,lo,hi,bound,state=candidates[0]
        if lo>=hi or type(bound) is not int or bound<0:
            return ('INVALID',left,None)
        if not lo<=tick<hi or state!='ACCEPTED':
            return ('UNPROVEN',left,None)
        total+=bound
    return ('PAPER_CHAIN',None,total)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')
def main():
    a,b,c=tuple((*pair,2,5,i,'ACCEPTED') for i,pair in enumerate(PATH,1))
    fixtures=(
        ((a,b,c),2,('PAPER_CHAIN',None,6)),
        ((a,b,c),5,('UNPROVEN','OBS',None)),
        ((a,c),3,('UNPROVEN','GAUGE',None)),
        ((a,b,(*c[:4],3,'HOLD')),3,('UNPROVEN','REF',None)),
        ((a,b,c,(*b[:4],9,'ACCEPTED')),3,('CONFLICT','GAUGE',None)),
        ((a,b,c,b),4,('PAPER_CHAIN',None,6)),
        ((a,b,(*c[:4],-1,'ACCEPTED')),3,('INVALID','REF',None)),
    )
    for rows,tick,want in fixtures:
        check(review(rows,tick),want)
    n=0
    for codes in product(range(4),repeat=3):
        rows=tuple((*PATH[i],2,3 if k==1 else 5,i+1,'HOLD' if k==2 else 'ACCEPTED')
                   for i,k in enumerate(codes) if k)
        if codes==(3,3,3):
            want=('PAPER_CHAIN',None,6)
        else:
            j=next(i for i,k in enumerate(codes) if k!=3)
            want=('UNPROVEN',PATH[j][0],None)
        check(review(rows,3),want)
        n+=1
    print(f'PASS fixed={len(fixtures)} independent={n} synthetic_only')
if __name__=='__main__':
    main()
