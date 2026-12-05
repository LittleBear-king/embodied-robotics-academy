"""Fictitious drawing symbols and explicit author tags only."""
from fractions import Fraction as F
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def risks(a,b,reject):
    return (F(b,a+b),F(a,a+b),reject)

def minimum(a,b,reject):
    r=risks(a,b,reject)
    m=min(r)
    return m,tuple(i for i,x in enumerate(r) if x==m)

def enumeration(labels,reject):
    def loss(pred,true):
        return reject if pred==2 else int(pred!=true)
    totals=tuple(sum(loss(p,y) for y in labels)/F(len(labels)) for p in range(3))
    winner=tuple(i for i in range(3) if not any(x<totals[i] for x in totals))
    return totals[winner[0]],winner

def global_risk(cells,reject):
    n=sum(a+b for a,b in cells)
    return sum((a+b)*minimum(a,b,reject)[0] for a,b in cells if a+b)/n

def main():
    cells=((3,1),(1,3))
    coarse=((4,4),)
    must(global_risk(coarse,F(1))==F(1,2),"coarse force")
    must(global_risk(cells,F(1))==F(1,4),"fine force")
    must(global_risk(coarse,F(1,3))==F(1,3),"coarse reject")
    must(global_risk(cells,F(1,3))==F(1,4),"fine guess")
    must(minimum(3,1,F(1,4))==(F(1,4),(0,2)),"tie")
    n=0
    for a,b,num,den in product(range(7),range(7),range(7),range(1,7)):
        if not a+b or num>den:
            continue
        c=F(num,den)
        must(minimum(a,b,c)==enumeration((0,)*a+(1,)*b,c),(a,b,c))
        n+=1
    m=0
    for a,b,u,v in product(range(4),repeat=4):
        if not a+b+u+v:
            continue
        cases=((a,b),(u,v))
        for c in (F(0),F(1,4),F(1,3),F(1,2),F(1)):
            separate=global_risk(cases,c)
            pool=global_risk(((a+u,b+v),),c)
            cost=[]
            for x,y in product(range(3),repeat=2):
                cost.append(((a+b)*risks(a,b,c)[x] if a+b else 0)+
                            ((u+v)*risks(u,v,c)[y] if u+v else 0))
            must(separate==min(cost)/F(a+b+u+v)<=pool,(cases,c))
            m+=1
    print("forced_coarse=1/2 forced_with_context=1/4")
    print("reject_cost=1/3 coarse=1/3 context=1/4 tie_at_1/4=yes")
    print(f"individual_cells={n} refinements={m}")
if __name__=="__main__":
    main()
