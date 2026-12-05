"""Paper times only. No clocks, inference, I/O, external data or device."""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Stamp:
    case:str
    clock:str
    era:int
    bounds:tuple[int,int]

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def derive(first, second):
    if first.case!=second.case:
        return ('IDENTITY',None)
    if (first.clock,first.era)!=(second.clock,second.era):
        return ('CLOCK',None)
    a,b=first.bounds
    c,d=second.bounds
    if a>b or c>d:
        return ('FORMAT',None)
    pair=(c-b,d-a)
    return ('ORDERED' if pair[0]>=0 else
            'REVERSED' if pair[1]<0 else 'ORDER_UNKNOWN',pair)

def oracle(a,b):
    values=[j-i for i,j in product(range(a[0],a[1]+1),
                                   range(b[0],b[1]+1))]
    ordered={v>=0 for v in values}
    status={frozenset({True}):'ORDERED',frozenset({False}):'REVERSED',
            frozenset({False,True}):'ORDER_UNKNOWN'}[frozenset(ordered)]
    return status,(min(values),max(values))

def main():
    def s(a,b,case='paper1',clock='V',era=1):
        return Stamp(case,clock,era,(a,b))
    source=s(1,3)
    finished=s(9,10)
    public=s(10,11)
    consume=s(12,13)
    must(derive(source,consume)==('ORDERED',(9,12)),'source age')
    must(derive(finished,consume)==('ORDERED',(2,4)),'finish age')
    must(derive(public,consume)==('ORDERED',(1,3)),'publication age')
    must(derive(s(7,8),consume)==('ORDERED',(4,6)),'same public, unlike source')
    must(derive(s(1,3,case='paper2'),consume)==('IDENTITY',None),'wrong paper')
    must(derive(s(1,3,clock='W'),consume)==('CLOCK',None),'clock')
    must(derive(s(1,3,era=2),consume)==('CLOCK',None),'era')
    must(derive(s(3,1),consume)==('FORMAT',None),'reversed interval')
    intervals=[(a,b) for a in range(12) for b in range(a,12)]
    count=0
    for a,b in product(intervals,repeat=2):
        must(derive(s(*a),s(*b))==oracle(a,b),(a,b))
        count+=1
    must(count==6084,count)
    print('source age=[9,12]; finish age=[2,4]; publication age=[1,3]')
    print('alternate source with same publication=[4,6]; four invalid cases retained')
    print(f'independent endpoint vs event-world checks={count}')

if __name__=='__main__':
    main()
