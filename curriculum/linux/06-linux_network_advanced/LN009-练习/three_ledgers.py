from fractions import Fraction as F
from itertools import product

def fairness(x):
    total=sum(x)
    return F(total*total,len(x)*sum(v*v for v in x)) if x and total else None

def chart(schedule, budget=6):
    if len(set(schedule))!=len(schedule) or any(flow not in ("A","B") for flow,_ in schedule):
        raise ValueError("invalid identity")
    counts=tuple(sum(f==flow for f,_ in schedule) for flow in ("A","B"))
    if not schedule:
        return 0,None,(0,0),None
    tail=tuple(max((t for t,(f,_) in enumerate(schedule,1) if f==flow),default=0) or None
               for flow in ("A","B"))
    misses=tuple(sum(f==flow and t>budget for t,(f,_) in enumerate(schedule,1))
                 for flow in ("A","B"))
    return sum(counts),fairness(counts),misses,tail

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    grouped=tuple((f,i) for f in "AB" for i in range(4))
    interleaved=tuple((f,i) for i in range(4) for f in "AB")
    skew=tuple((f,i) for f,n in (("A",7),("B",1)) for i in range(n))
    eq(chart(grouped),(8,1,(0,2),(4,8)))
    eq(chart(interleaved),(8,1,(1,1),(7,8)))
    eq(chart(skew),(8,F(16,25),(1,1),(7,8)))
    eq(chart(grouped,8),(8,1,(0,0),(4,8)))
    eq(chart(grouped,0),(8,1,(4,4),(4,8)))
    eq(chart(()),(0,None,(0,0),None))
    eq(chart((("A",0),)),(1,F(1,2),(0,0),(1,None)))
    eq(fairness((0,0)),None)
    eq(fairness((1,4)),F(25,34))
    eq(fairness((2,8)),F(25,34))
    n=0
    for seq,budget in product(product("AB",repeat=8),range(9)):
        cards=tuple((f,i) for i,f in enumerate(seq))
        sets={f:{k+1 for k,c in enumerate(seq) if c==f} for f in "AB"}
        a,b=map(len,sets.values())
        oracle_j=1-F((a-b)**2,2*(a*a+b*b))
        late=set(range(budget+1,9))
        eq(chart(cards,budget),(8,oracle_j,tuple(len(s&late) for s in sets.values()),
            tuple(max(s) if s else None for s in sets.values())))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 10 fixed checks; {n} independent set/cross-term contrasts")
    print("Grouped / alternating: throughput 8 per window, fairness 1; late A/B=0/2 and 1/1. Skew 7:1 -> Jain 16/25.")

if __name__=="__main__":
    main()
