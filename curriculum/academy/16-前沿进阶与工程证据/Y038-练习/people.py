from itertools import product
from fractions import Fraction as Q

# Fictional tickets only. Names are abstract group codes, not real people.
ROWS=(
    ("a1",("A",),"s1","regular",1),
    ("a1-copy",("A",),"s1","regular",1),
    ("a2",("A",),"s2","challenge",1),
    ("b1",("B",),"s3","regular",-1),
    ("joint",("B","C"),"s4","regular",-1),
    ("c1",("C",),"s5","challenge",-1),
    ("unbound",None,"s6","challenge",0),
)

def audit(a):
    train=tuple(r for r,x in zip(ROWS,a) if x==1)
    test=tuple(r for r,x in zip(ROWS,a) if x==2)
    person=lambda rows:{p for r in rows for p in (r[1] or ())}
    people=tuple(sorted(person(train)&person(test)))
    sessions=tuple(sorted({r[2] for r in train}&{r[2] for r in test}))
    unseen=tuple(sorted({r[3] for r in test}-{r[3] for r in train}))
    unknown=tuple(r[0] for r in (*train,*test) if r[1] is None)
    return bool(train and test),people,sessions,unseen,unknown

def oracle(a):
    train,test=(sum(1<<i for i,t in enumerate(a) if t==k) for k in (1,2))
    def both(ms):
        return tuple(s for s,b in ms if train&b and test&b)
    people=both((("A",7),("B",24),("C",48)))
    sessions=both((("s1",3),("s2",4),("s3",8),("s4",16),("s5",32),("s6",64)))
    unseen=tuple(s for s,b in (("challenge",100),("regular",27)) if test&b and not train&b)
    return bool(train and test),people,sessions,unseen,("unbound",) if (train|test)&64 else ()

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    same=(1,2,0,0,0,0,0)
    separate_day=(1,0,2,0,0,0,0)
    joint=(0,0,0,0,1,2,0)
    hold_A=(2,2,2,1,1,1,0)
    unknown=(0,0,0,1,0,0,2)
    need(audit(same),(True,("A",),("s1",),(),()))
    need(audit(separate_day),(True,("A",),(),("challenge",),()))
    need(audit(joint),(True,("C",),(),("challenge",),()))
    need(audit(hold_A),(True,(),(),(),()))
    need(audit(unknown),(True,(),(),("challenge",),("unbound",)))
    need(audit((0,)*7),(False,(),(),(),()))
    need((ROWS[0][4]-ROWS[1][4])**2,0)
    need(Q(sum((r[4]+1)**2 for r,t in zip(ROWS,hold_A) if t==2),3),4)
    need((Q(4,5),(Q(4,4)+Q(0,1))/2),(Q(4,5),Q(1,2)))
    n=0
    for a in product((0,1,2),repeat=7):
        need(audit(a),oracle(a))
        n+=1
    need(n,2187)
    print("9 anchors; 2187 assignments: participant/session/condition sets == independent bitmaps")
    print("session split can leak person; joint contributor overlaps; unknown does not certify disjointness")
    print("intentional alias memory error 0; independent actor toy MSE 4; micro 4/5 vs macro 1/2")

if __name__=="__main__":
    main()
