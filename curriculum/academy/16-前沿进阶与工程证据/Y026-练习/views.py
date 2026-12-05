from fractions import Fraction as Q
from itertools import combinations, product

BASE=(0,2,4)
WORLD=tuple(product(range(-2,6),range(1,7)))

def project(i,x,z):
    return Q(x-BASE[i],z)

def candidates(rows):
    return tuple((x,z) for x,z in WORLD
                 if all(u is None or Q(x-BASE[i],z)==u for i,u in enumerate(rows)))

def analytic(rows):
    seen=tuple((b,u) for b,u in zip(BASE,rows) if u is not None)
    if not seen:
        return WORLD
    b,u=seen[0]
    if len(seen)==1:
        return tuple(sorted((int(x),z) for z in range(1,7)
                            if (x:=b+u*z).denominator==1 and -2<=x<=5))
    c,v=seen[1]
    if u==v:
        return ()
    z=Q(c-b,u-v)
    x=b+u*z
    p=(x,z)
    return ((int(x),int(z)),) if p in WORLD and all(x==ci+vi*z for ci,vi in seen) else ()

def gate(records,cut,epoch,cal):
    # Rows are known expected slots; None is no admissible receipt.
    report=[]
    for r in records:
        if r is None:
            report.append(("absent",None))
        else:
            u,stamp,e,k=r
            flags=tuple(name for flag,name in
                        ((stamp>cut,"late"),(e!=epoch,"epoch"),(k!=cal,"cal"))
                        if flag)
            report.append(("+".join(flags),None) if flags else ("available",u))
    return tuple(report)

def need(x,y):
    if x!=y:
        raise SystemExit(f"{x!r} != {y!r}")

def main():
    full=(Q(1,4),Q(-1,4),Q(-3,4))
    need(candidates(full),((1,4),))
    for i,j in combinations(range(3),2):
        sub=tuple(u if k in (i,j) else None for k,u in enumerate(full))
        need(analytic(sub),((1,4),))
    need(candidates((Q(1,2),None,None)),((1,2),(2,4),(3,6)))
    need(analytic((Q(1,4),Q(1,4),None)),())
    need(analytic((Q(1,4),Q(-1,4),Q(-1,4))),())
    need(analytic((None,None,None)),WORLD)
    rs=((Q(1,4),4,2,1),(Q(-1,4),5,2,1),(Q(-3,4),6,1,0))
    need(gate(rs,5,2,1),(("available",Q(1,4)),("available",Q(-1,4)),("late+epoch+cal",None)))
    need(gate((None,rs[1],rs[2]),4,2,1),(("absent",None),("late",None),("late+epoch+cal",None)))
    vals=(None,Q(-2),Q(-1),Q(-3,4),Q(-1,2),Q(-1,4),Q(0),Q(1,4),Q(1,2),Q(1))
    n=0
    for rows in product(vals,repeat=3):
        need(candidates(rows),analytic(rows))
        n+=1
    for x,z in WORLD:
        for mask in product((False,True),repeat=3):
            rows=tuple(project(i,x,z) if used else None for i,used in enumerate(mask))
            need(candidates(rows),analytic(rows))
            if sum(mask)>=2:
                need(analytic(rows),((x,z),))
            n+=1
    need(n,1384)
    print("10 anchors; 1384 finite cases: ray intersection == independent world grid")
    print("full and any pair recover (1,4); sole u=1/2 has three depths; late/epoch/cal reasons retained")

if __name__=="__main__":
    main()
