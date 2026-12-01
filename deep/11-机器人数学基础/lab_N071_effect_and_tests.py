"""Exact sign-test witness and multiple-comparison arithmetic; offline only."""
from fractions import Fraction as F
from itertools import product
from math import comb

def p_sign(values):
    data=[v for v in values if v!=0]
    n=len(data)
    if not n:raise ValueError("no nonzero paired effects")
    k=min(sum(v>0 for v in data),sum(v<0 for v in data))
    return min(F(1),F(2*sum(comb(n,j) for j in range(k+1)),2**n))

def run():
    d=[F(1,50)]*18+[-F(1,50)]*2
    p=p_sign(d)
    assert p==F(211,524288)<F(1,100)
    assert sum(d)/20==F(2,125)<F(1,10)
    assert max(d)<F(1,10)
    print("PASS strongly significant signs can describe a tiny practical effect")
    assert p_sign([10000*v for v in d])==p
    assert sum(10000*v for v in d)/20>F(1,10)
    assert p_sign(d+[0,0])==p
    print("PASS sign p-value loses magnitude; zero tie handling is explicit")
    small=[-1]+[1]*7
    extreme=sum(abs(sum(signs))>=6 for signs in product([-1,1],repeat=8))
    assert p_sign(small)==F(extreme,256)==F(9,128)>F(1,20)
    scenario=[1,1,1,1,-1]
    repeated=[x for x in scenario for _ in range(4)]
    assert p_sign(scenario)==F(3,8) and p_sign(repeated)<F(1,20)
    print("PASS exact toy null enumeration and repeated-unit false significance")
    alpha=F(1,20)
    m=20
    fwer=1-(1-alpha)**m
    assert F(64,100)<fwer<F(65,100)
    bonf=alpha/m
    assert bonf==F(1,400) and m*bonf==alpha
    assert p<bonf
    print("PASS multiplicity probability and dependence-safe Bonferroni budget")
    same_event=alpha
    assert same_event<fwer
    candidate=[F(1,1000),F(1,50),F(1,20),F(1,2)]
    assert sum(q<=alpha for q in candidate)==3
    assert [q for q in candidate if q<=alpha/len(candidate)]==[F(1,1000)]
    print("PASS a family decision is not an unlabelled best p-value")
    alt=[F(3,5),F(1,2),F(4,5),F(-1,5)]
    assert sum(alt)/4>F(1,10) and p_sign(alt)>alpha
    try:p_sign([0,0])
    except ValueError: pass
    else:raise AssertionError("undefined evidence accepted")
    print("PASS non-significance does not demonstrate small or zero effect")
if __name__=="__main__":
    run()

