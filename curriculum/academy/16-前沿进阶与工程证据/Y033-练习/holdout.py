from fractions import Fraction as Q
from itertools import product

# Fabricated identifiers, latent origins, generator conditions, paper times and targets.
R=(
    ("a-raw","A","regular",0,1),
    ("alfa-alt","A","regular",12,1),
    ("b-raw","B","regular",1,-1),
    ("bravo-alt","B","regular",2,-1),
    ("c-raw","C","challenge",3,2),
    ("charlie-alt","C","challenge",20,2),
    ("d-raw","D","challenge",4,2),
)

def audit(assign,c):
    train=tuple(row for row,m in zip(R,assign) if m==1)
    test=tuple(row for row,m in zip(R,assign) if m==2)
    overlap=tuple(sorted({r[1] for r in train}&{r[1] for r in test}))
    return bool(train and test),overlap,(
        bool(c and test and all(r[2]==c for r in test) and all(r[2]!=c for r in train))
    )

def oracle(assign,c):
    train=sum(1<<i for i,k in enumerate(assign) if k==1)
    test=sum(1<<i for i,k in enumerate(assign) if k==2)
    origins=(("A",3),("B",12),("C",48),("D",64))
    conditions={"regular":15,"challenge":112}
    overlap=tuple(g for g,m in origins if (train&m) and (test&m))
    mask=conditions.get(c,0)
    return bool(train and test),overlap,bool(mask and test and not (test&~mask) and not (train&mask))

def means(ys):
    return Q(sum(ys),len(ys))

def loss(ys,p):
    return means(tuple((y-p)**2 for y in ys))

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    naive=(1,2,1,2,1,2,0)
    hold_A=(2,2,1,1,0,0,0)
    hold_C=(1,1,1,1,2,2,0)
    same_cond=(1,1,1,1,2,2,1)
    need(audit(naive,"challenge"),(True,("A","B","C"),False))
    need(audit(hold_A,"challenge"),(True,(),False))
    need(audit(hold_C,"challenge"),(True,(),True))
    need(audit(same_cond,"challenge"),(True,(),False))
    # This diagnostic intentionally leaks a source lookup, NOT a predictive policy.
    memory={row[1]:row[4] for row,m in zip(R,naive) if m==1}
    pairs=tuple((row[4],memory[row[1]]) for row,m in zip(R,naive) if m==2)
    need(means(tuple((a-b)**2 for a,b in pairs)),0)
    need(loss((1,1),means((-1,-1))),4)
    p=means((1,-1))
    need((p,loss((1,-1),p),p in (-1,1)),(0,1,False))
    need(loss((2,2),p),4)
    need((means((1,)*9+(-1,)),means((1,-1))),(Q(4,5),0))
    n=0
    for assign in product((0,1,2),repeat=len(R)):
        for condition in (None,"regular","challenge"):
            need(audit(assign,condition),oracle(assign,condition))
            n+=1
    need(n,6561)
    print("9 anchors; 6561 splits: source/condition sets == independent row bit masks")
    print("renamed source leakage MSE 0; independent source 4; challenge 4; midpoint 0 has no mode support")

if __name__=="__main__":
    main()
