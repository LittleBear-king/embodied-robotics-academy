"""In-memory fictitious shapes and seals only."""
from fractions import Fraction as F
from itertools import product,permutations

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def render(rows,layout="neutral"):
    if layout=="by-seal":
        rows=sorted(rows,key=lambda r:r[2])
    return tuple((i,shape) for i,shape,_ in rows)

def oracle(rows):
    # Individual field selection, with the declared initial ledger index.
    return tuple(zip([row[0] for row in rows],[row[1] for row in rows]))

def scores(a,b):
    n=len(a)
    nk=sum(x==y for x,y in zip(a,b))
    mu=sum(a)*sum(b)+(n-sum(a))*(n-sum(b))
    o=F(nk,n); e=F(mu,n*n)
    return o,e,(o-e)/(1-e) if e!=1 else None

def main():
    base=tuple(zip(range(4),("round","square","round","square"),(1,0,1,0)))
    flip=tuple((i,x,1-s) for i,x,s in base)
    must(render(base)==render(flip),"neutral view")
    must(render(base,"by-seal")!=render(flip,"by-seal"),"layout leakage")
    n=0
    for p in permutations(base):
        out=render(p)
        must(out==oracle(p),"projection")
        for seals in product((0,1),repeat=4):
            q=tuple((i,x,s) for (i,x,_),s in zip(p,seals))
            must(out==render(q),"counterfactual")
            n+=1
    worlds=0
    patterns=tuple(product((0,1),repeat=4))
    for a,b in product(patterns,repeat=2):
        o,e,k=scores(a,b)
        expected_o=F(sum(a[i]==b[i] for i in range(4)),4)
        expected_e=F(sum(x==y for x,y in product(a,b)),16)
        must((o,e)==(expected_o,expected_e),"oracle")
        must(k is None if e==1 else k*(1-e)==o-e,"residual")
        worlds+=1
    truth=(0,1,0,1); same_wrong=(1,0,1,0)
    must(scores(same_wrong,same_wrong)==(1,F(1,2),1),"agreement")
    must(scores(same_wrong,truth)==(0,F(1,2),-1),"accuracy")
    print("same_view=yes group_sorted_view_changes=yes")
    print("common_wrong_agreement=1 reference_accuracy=0")
    print(f"projection_cases={n} agreement_tables={worlds}")

if __name__=="__main__":
    main()
