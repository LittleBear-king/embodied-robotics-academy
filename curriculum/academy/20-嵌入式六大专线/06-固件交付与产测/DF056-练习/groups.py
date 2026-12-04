from fractions import Fraction as F
from itertools import product
CELLS=tuple(product('AB','XY'))

def summarize(rows):
    ledger={}
    for station,operator,rep,value in rows:
        if (station,operator) not in CELLS or rep not in (1,2):
            return ('INVALID',)
        k=station,operator,rep
        if k in ledger and ledger[k]!=value:
            return ('CONFLICT',)
        ledger[k]=value
    if len(ledger)!=8:
        return ('UNPROVEN',)
    groups=[tuple(ledger[*cell,rep] for rep in (1,2)) for cell in CELLS]
    means=[F(sum(pair),2) for pair in groups]
    a,b,c,d=means
    w=sum((F(v)-m)**2 for pair,m in zip(groups,means) for v in pair)
    return ('PAPER_GROUPED',w,(c+d-a-b)/2,(b+d-a-c)/2,d-c-b+a)

def rows(pairs):
    return tuple((*cell,i+1,v) for cell,pair in zip(CELLS,pairs) for i,v in enumerate(pair))

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    base=rows(((0,2),(2,4),(4,6),(6,8)))
    check(summarize(base),('PAPER_GROUPED',8,4,2,0))
    check(summarize(base[::-1]),('PAPER_GROUPED',8,4,2,0))
    check(summarize(base[:-1]+(base[0],)),('UNPROVEN',))
    check(summarize(base+((*base[0][:3],9),)),('CONFLICT',))
    check(summarize(base+(('C','X',1,0),)),('INVALID',))
    check(summarize(rows(((0,0),(0,0),(0,0),(4,4)))),('PAPER_GROUPED',0,2,2,4))
    n=0
    for values in product(range(3),repeat=8):
        pairs=tuple(zip(values[0::2],values[1::2]))
        sums=tuple(sum(p) for p in pairs)
        expected=('PAPER_GROUPED',F(sum((values[i]-values[i+1])**2 for i in (0,2,4,6)),2),
                  F(sum(k*s for k,s in zip((-1,-1,1,1),sums)),4),
                  F(sum(k*s for k,s in zip((-1,1,-1,1),sums)),4),
                  F(sum(k*s for k,s in zip((1,-1,-1,1),sums)),2))
        check(summarize(rows(pairs)),expected)
        n+=1
    print(f'PASS fixed=6 independent={n} synthetic_only')

if __name__=='__main__':
    main()
