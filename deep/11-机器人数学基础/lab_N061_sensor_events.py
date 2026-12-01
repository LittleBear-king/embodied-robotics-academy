"""Exact finite event algebra with deterministic synthetic sensor windows."""
from fractions import Fraction as F
from itertools import product

LEDGER={("normal","quiet"):60,("late","notice"):12,("late","quiet"):8,
        ("missing","notice"):15,("missing","quiet"):5}

def case_space():
    return {(mode,signal,k) for (mode,signal),n in LEDGER.items()
            for k in range(n)}

def wp(event):
    return F(sum(n for pair,n in LEDGER.items() if pair in event),
             sum(LEDGER.values()))

def run():
    coarse=set(LEDGER)
    allcases=case_space()
    assert len(coarse)==5 and len(allcases)==100
    late={p for p in coarse if p[0]=="late"}
    miss={p for p in coarse if p[0]=="missing"}
    ack={p for p in coarse if p[1]=="notice"}
    mapped=lambda E:{w for w in allcases if w[:2] in E}
    for E in [coarse,late,miss,ack,late|miss,late&ack,coarse-miss]:
        assert wp(E)==F(len(mapped(E)),len(allcases))
    assert wp(late)==wp(miss)==F(1,5)
    assert F(len(late),len(coarse))==F(2,5)!=wp(late)
    print("PASS fine-grained counting equals weighted ledger, not equal coarse rows")
    assert not (late&miss) and wp(late)*wp(miss)==F(1,25)!=wp(late&miss)
    assert wp(late|miss)==F(2,5)
    assert wp(ack)==F(27,100) and wp(ack&late)==F(12,100)
    assert wp(ack|late)==wp(ack)+wp(late)-wp(ack&late)==F(35,100)
    print("PASS two positive mutually exclusive events are not independent")
    assert coarse-(late|miss)==(coarse-late)&(coarse-miss)
    assert wp(coarse-(late|miss))==F(3,5)
    assert wp(coarse-ack)==F(73,100)
    print("PASS complements depend on the declared complete experiment")
    retr=allcases-mapped(miss)
    late_only=retr&mapped(late)
    assert F(len(late_only),len(retr))==F(1,4)!=wp(late)
    print("PASS change of denominator after dropping missing windows")
    expanded=set(product(allcases,[0,1]))
    A={w for w in expanded if w[0][:2] in late}
    B={w for w in expanded if w[1]==1}
    P=lambda w:F(len(w),len(expanded))
    assert A&B and P(A&B)==P(A)*P(B)==F(1,10)
    print("PASS independent tag overlaps with the late event")
    times=[F(80),F(100),F(101),F(150),None]
    mode=lambda t: "missing" if t is None or t>150 else "normal" if t<=100 else "late"
    assert [mode(t) for t in times]==["normal","normal","late","late","missing"]
    assert mode(F(151))=="missing"
    print("PASS endpoint convention makes classes disjoint")
if __name__=="__main__":
    run()

