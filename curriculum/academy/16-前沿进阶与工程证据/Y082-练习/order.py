"""Synthetic rule-order arithmetic, no participants, policies, models or systems."""
from fractions import Fraction as Q
from itertools import product

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def paper(base_a,base_b,effect,period,from_a,from_b):
    ab=(base_a,base_a+effect+period+from_a)
    ba=(base_b+effect,base_b+period+from_b)
    x=ab[1]-ab[0]
    y=ba[0]-ba[1]
    return x,y,Q(x+y,2)

def contrast(effect,period,from_a,from_b):
    return (effect+period+from_a,effect-period-from_b,
            Q(effect)+Q(from_a-from_b,2))

def main():
    must(paper(10,30,2,4,0,0)==(6,-2,2),'balanced period')
    must(paper(10,30,2,4,3,1)==(9,-3,3),'different carryover')
    must(paper(10,30,2,4,3,3)==(9,-5,2),'symmetric carryover')
    n=0
    for raw in product(range(-2,3),repeat=6):
        a,b,e,p,u,v=raw
        must(paper(*raw)==contrast(e,p,u,v),raw)
        n+=1
    must(n==15625,n)
    print('no carryover: AB=6 BA=-2 balanced=2')
    print('unequal carryover: AB=9 BA=-3 balanced=3, direct=2')
    print('independent position scores vs contrast=15625')
if __name__=='__main__':
    main()
