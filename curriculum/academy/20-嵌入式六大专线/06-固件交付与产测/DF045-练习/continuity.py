from itertools import product
PAIRS={'A':'JOIN','B':'SEPARATE'}

def review(rows):
    table={}
    for revision,pair,interval in rows:
        if revision!='R2':
            continue
        if pair not in PAIRS or len(interval)!=2 or any(type(x) is not int or x<0 for x in interval) or interval[0]>interval[1]:
            return ('INVALID',())
        if pair in table and table[pair]!=interval:
            return ('CONFLICT',(pair,))
        table[pair]=interval
    unexpected=[]
    unclear=[]
    for pair, policy in PAIRS.items():
        if pair not in table:
            unclear.append(pair)
            continue
        lo,hi=table[pair]
        if hi<=2:
            if policy=='SEPARATE':
                unexpected.append(pair)
        elif lo>=5:
            if policy=='JOIN':
                unexpected.append(pair)
        else:
            unclear.append(pair)
    return ('CONTRADICTION',tuple(unexpected)) if unexpected else ('UNPROVEN',tuple(unclear)) if unclear else ('PAPER_MATCH',())

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    a=('R2','A',(1,2))
    b=('R2','B',(5,6))
    fixtures=(
        ((a,b),('PAPER_MATCH',())),
        ((a,('R2','B',(1,2))),('CONTRADICTION',('B',))),
        ((b,('R2','A',(5,5))),('CONTRADICTION',('A',))),
        ((a,('R2','B',(3,4))),('UNPROVEN',('B',))),
        ((a,('R1','B',(5,6))),('UNPROVEN',('B',))),
        ((a,a,b),('PAPER_MATCH',())),
        ((a,b,('R2','A',(2,3))),('CONFLICT',('A',))),
        ((a,('R2','B',(5,4))),('INVALID',())),
    )
    for rows,want in fixtures:
        check(review(rows),want)
    pairs=tuple((i,j) for i in range(7) for j in range(i,7))
    n=0
    for x,y in product(pairs,repeat=2):
        evidence=tuple({('JOIN' if k in (0,1,2) else 'SEPARATE' if k in (5,6) else '?') for k in range(lo,hi+1)} for lo,hi in (x,y))
        bad=tuple(pair for pair,want,o in zip('AB',('SEPARATE','JOIN'),evidence) if o=={want})
        missing=tuple(pair for pair,o in zip('AB',evidence) if len(o)!=1 or '?' in o)
        predicted=('CONTRADICTION',bad) if bad else ('UNPROVEN',missing) if missing else ('PAPER_MATCH',())
        check(review((('R2','B',y),('R2','A',x))),predicted)
        n+=1
    print(f'PASS fixed={len(fixtures)} independent={n} synthetic_only')

if __name__=='__main__':
    main()
