"""Paper visual labels and time boxes only; no clocks, model or device."""
from itertools import product

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def verdict(source,use,limit,compatible=True,linked=True):
    if not linked:
        return 'UNLINKED'
    if not compatible:
        return 'CLOCK_UNCLEAR'
    a,b=source
    c,d=use
    if a>b or c>d or limit<0:
        return 'FORMAT'
    lo,hi=c-b,d-a
    if hi<0:
        return 'FUTURE_ONLY'
    if lo<0:
        return 'TIME_UNCLEAR'
    if hi<=limit:
        return 'FRESH'
    if lo>limit:
        return 'STALE'
    return 'BOUNDARY_UNCLEAR'

def oracle(old,new,limit):
    outcomes=set()
    for s,u in product(range(old[0],old[1]+1),range(new[0],new[1]+1)):
        outcomes.add('FUTURE_ONLY' if u<s else 'STALE' if u-s>limit else 'FRESH')
    if len(outcomes)==1:
        return next(iter(outcomes))
    return 'TIME_UNCLEAR' if 'FUTURE_ONLY' in outcomes else 'BOUNDARY_UNCLEAR'

def main():
    fixed=(((1,3),(12,13),8,'STALE'),
           ((7,8),(12,13),8,'FRESH'),
           ((4,6),(11,12),6,'BOUNDARY_UNCLEAR'),
           ((5,8),(7,9),6,'TIME_UNCLEAR'),
           ((5,5),(11,11),6,'FRESH'),
           ((10,11),(12,13),8,'FRESH'))
    for a,b,t,wanted in fixed:
        must(verdict(a,b,t)==wanted,(a,b,t,wanted))
    must(verdict((1,3),(12,13),8,linked=False)=='UNLINKED','lineage')
    must(verdict((1,3),(12,13),8,compatible=False)=='CLOCK_UNCLEAR','clock')
    must(verdict((3,1),(12,13),8)=='FORMAT','format')
    intervals=[(a,b) for a in range(9) for b in range(a,9)]
    tested=0
    for a,b,t in product(intervals,intervals,range(9)):
        must(verdict(a,b,t)==oracle(a,b,t),(a,b,t))
        tested+=1
    must(tested==18225,tested)
    print('same publication: old source STALE, recent source FRESH')
    print('exact boundary inclusive; mixed range or chronology kept unknown')
    print('independent endpoint vs all virtual worlds=18225')
if __name__=='__main__':
    main()
