"""Equal empirical means, different downside; signed trajectory returns."""
from fractions import Fraction as Q
from dataclasses import dataclass,replace

@dataclass(frozen=True)
class Run:
    ident:str; source:str; split:str; policy:str
    rewards:tuple[int,...]; complete:bool=True

def returns(rows,gamma):
    if not 0<=gamma<=1: raise ValueError('gamma')
    observed,groups=set(),{}
    res={}
    for r in rows:
        if r.ident in observed: raise ValueError('duplicate')
        observed.add(r.ident)
        if groups.setdefault(r.source,r.split)!=r.split: raise ValueError('leak')
        if not r.complete or not r.rewards: raise ValueError('unknown tail')
        key=(r.split,r.policy)
        res.setdefault(key,[]).append(sum(gamma**i*x for i,x in enumerate(r.rewards)))
    return res

def metrics(xs):
    mean=sum(xs,Q(0))/len(xs)
    var=sum((x-mean)**2 for x in xs)/len(xs)
    floor=Q(sum(x<0 for x in xs),len(xs))
    return mean,var,floor,min(xs)

def main():
    rows=[Run('a','g0','train','steady',(2,)),Run('b','g0','train','steady',(2,)),
          Run('c','g1','test','steady',(2,)),Run('d','g1','test','steady',(2,)),
          Run('e','g1','test','wide',(-2,)),Run('f','g1','test','wide',(6,))]
    r=returns(rows,Q(1,2))
    assert metrics(r['test','steady'])==(2,0,0,2)
    assert metrics(r['test','wide'])==(2,16,Q(1,2),-2)
    assert metrics(r['test','wide'][::-1])==metrics(r['test','wide'])
    same_first=[replace(rows[2],rewards=(1,-4)),replace(rows[3],rewards=(1,4))]
    assert sorted(returns(same_first,Q(1,2))['test','steady'])==[-1,3]
    for bad,why in [(rows+rows[:1],'duplicate'),(rows+[replace(rows[0],ident='x',split='test')],'leak'),
                    ([replace(rows[0],complete=False)],'unknown tail')]:
        try: returns(bad,Q(1,2))
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('both means=2; variance=0/16; negative probability=0/1/2; tail cutoff and 3 rejects passed')
if __name__=='__main__': main()
