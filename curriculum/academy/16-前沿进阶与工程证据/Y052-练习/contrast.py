from collections import Counter
from fractions import Fraction as F
from itertools import product

def metrics(answers):
    counts=Counter(answers)
    if not counts:
        return None
    return max(counts.values()),F(sum(n*n for n in counts.values()),len(answers)),sum(n==1 for n in counts.values())

def witness(answers):
    if not answers:
        return None
    branches=tuple(sum(1 for cand in answers if cand==seen) for seen in answers)
    return max(branches),F(sum(branches),len(branches)),branches.count(1)

def pair(expected,pred):
    if "?" in expected:
        return "outside-exact-target"
    if pred==expected:
        return "pair-pass"
    if len(set(expected))==1 and pred[0]!=pred[1]:
        return "surface-instability"
    if expected[0]!=expected[1] and pred[0]==pred[1]:
        return "insensitive"
    return "both-or-one-wrong"

def by_reference(expected,pred):
    if any(x not in "AB" for x in expected):
        return "outside-exact-target"
    if all(a==b for a,b in zip(expected,pred)):
        return "pair-pass"
    changed_in=expected[0]!=expected[1]
    changed_out=pred[0]!=pred[1]
    return {(False,True):"surface-instability",(True,False):"insensitive"}.get((changed_in,changed_out),"both-or-one-wrong")

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    ask1=("near","near","far","far")
    ask2=("red","red","red","blue")
    ask3=("same","same","same","same")
    ask4=("a","b","c","d")
    expected=((2,F(2),0),(3,F(5,2),1),(4,F(4),0),(1,F(1),4))
    require(tuple(metrics(q) for q in (ask1,ask2,ask3,ask4))==expected,"question anchors")
    text_pairs=(("AA","AA"),("AB","AA"),("AB","BA"),("AA","AB"))
    classes=tuple(pair(e,p) for e,p in text_pairs)
    require(classes==("pair-pass","insensitive","both-or-one-wrong","surface-instability"),"pair anchor")
    item_rate=F(sum(a==b for e,p in text_pairs for a,b in zip(e,p)),8)
    require(item_rate==F(1,2) and classes.count("pair-pass")==1,"coverage anchor")
    n=0
    for length in range(8):
        for answers in product(range(3),repeat=length):
            require(metrics(answers)==witness(answers),"partition witness")
            n+=1
    m=0
    for e0,e1,p0,p1 in product("AB?",repeat=4):
        e,p=e0+e1,p0+p1
        require(pair(e,p)==by_reference(e,p),"contrast witness")
        m+=1
    print("equal-prior residual tests",expected)
    print("items",item_rate,"complete pairs",F(1,4),"labels",classes)
    print("independent",n,"partitions",m,"contrast pairs")
if __name__=="__main__":
    main()
