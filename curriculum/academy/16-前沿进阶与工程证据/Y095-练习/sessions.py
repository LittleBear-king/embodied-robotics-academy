"""Synthetic paper sessions only; no model, file, network, clock or device."""
from fractions import Fraction as F
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def metrics(tables):
    total=sum(sum(t) for t in tables)
    correct=sum(t[0] for t in tables)
    answered=sum(t[0]+t[1] for t in tables)
    macro_cover=sum(F(t[0]+t[1],sum(t)) for t in tables)/len(tables)
    by=[F(a,a+b) for a,b,c in tables if a+b]
    return F(answered,total),F(correct,answered) if answered else None,macro_cover,sum(by)/len(by) if by else None,len(by)

def oracle(tables):
    cases=[tuple((1,)*a+(0,)*b+(None,)*c) for a,b,c in tables]
    def ratio(xs): 
        return F(xs.count(1),len(xs)) if xs else None
    eligible=[[x for x in xs if x is not None] for xs in cases]
    merged=[x for xs in eligible for x in xs]
    micro_cover=F(len(merged),sum(map(len,cases)))
    macro_cover=sum(F(len(xs),len(row)*len(cases)) for xs,row in zip(eligible,cases))
    supported=[ratio(xs) for xs in eligible if xs]
    return micro_cover,ratio(merged),macro_cover,sum(supported)/len(supported) if supported else None,len(supported)

def main():
    demo_sources={"paper-demo-1","paper-demo-2"}
    frozen={"a":0,"b":1}
    held=(
      ("paper-held-1",(("a",0),)*4+(("b",1),)*3+(("b",0),)),
      ("paper-held-2",(("a",0),("a",1),("z",0),("z",1))),
      ("paper-held-3",(("z",0),("z",1))),
    )
    must(not demo_sources.intersection(s for s,ts in held),"ultimate source overlap")
    tables=[]
    for _,xs in held:
        outcomes=[None if x not in frozen else int(frozen[x]==y) for x,y in xs]
        tables.append((outcomes.count(1),outcomes.count(0),outcomes.count(None)))
    must(tables==[(7,1,0),(1,1,2),(0,0,2)],tables)
    must(metrics(tables)==(F(5,7),F(4,5),F(1,2),F(11,16),2),tables)
    n=0
    space=[t for t in product(range(3),repeat=3) if sum(t)>0]
    for rows in product(space,repeat=3):
        must(metrics(rows)==oracle(rows)==metrics(rows[::-1]),rows)
        n+=1
    print("per_session=(7,1,0);(1,1,2);(0,0,2)")
    print("micro_cover=5/7 micro_answered_acc=4/5 macro_cover=1/2 macro_answered_acc=11/16 on_2_of_3")
    print(f"independent_session_tables={n}")

if __name__=="__main__":
    main()
