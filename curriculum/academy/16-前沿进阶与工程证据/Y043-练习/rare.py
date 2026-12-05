from fractions import Fraction as F
from itertools import product

def bounds(labels):
    if not labels:
        return None
    r, u = labels.count("R"), labels.count("?")
    return F(r,len(labels)), F(r+u,len(labels))

def witness(labels):
    if not labels:
        return None
    vals = []
    for bits in product((0,1), repeat=labels.count("?")):
        it = iter(bits)
        vals.append(F(sum(next(it) if x == "?" else int(x == "R")
                          for x in labels), len(labels)))
    return min(vals), max(vals)

def paper(common, rare, c):
    n = len(common)+len(rare)
    p = (F(len(common),n),F(len(rare),n))
    q = (1-c,c)
    if any(x and not y for x,y in zip(p,q)):
        return None
    avg = [F(sum(g),len(g)) for g in (common,rare)]
    sec = [F(sum(x*x for x in g),len(g)) for g in (common,rare)]
    goal = sum(x*y for x,y in zip(p,avg))
    raw = sum(x*y for x,y in zip(q,avg))
    second = sum(x*x*z/y for x,y,z in zip(p,q,sec))
    return goal, raw, second-goal*goal

def expand(common, rare, c):
    qc, qr = 1-c,c
    if not qc or not qr:
        return None
    scale = qc.denominator*qr.denominator*len(common)*len(rare)
    tickets = []
    for group, prob in ((common,qc),(rare,qr)):
        m = prob*scale/len(group)
        if m.denominator != 1:
            raise SystemExit("nonintegral wheel")
        corrected = F(scale,m.numerator*(len(common)+len(rare)))
        for x in group:
            tickets.extend([(x,x*corrected)]*m.numerator)
    good = sum((g for _,g in tickets),F(0))/len(tickets)
    raw = F(sum(x for x,_ in tickets),len(tickets))
    var = sum((g-good)**2 for _,g in tickets)/len(tickets)
    return good,raw,var

def require(ok, why):
    if not ok:
        raise SystemExit(why)

def main():
    labels = tuple("NNNNNNRR??")
    common, rare = (0,0,0,2,2,2),(4,6)
    require(bounds(labels)==(F(1,5),F(2,5)), "state range")
    mixed=paper(common,rare,F(1,2))
    native=paper(common,rare,F(1,4))
    require(mixed==(F(2),F(3),F(3,2)) and native==(F(2),F(2),F(4)), "manual scores")
    require(paper(common,rare,F(1)) is None, "support test")
    # Two different labelled windows from the same fictional source group.
    rare_windows = (("r1","s"),("r2","s"))
    require(len({w for w,_ in rare_windows})==2 and len({s for _,s in rare_windows})==1,"source unit")
    states=0
    for k in range(8):
        for v in product("NR?",repeat=k):
            require(bounds(v)==witness(v), f"states {v}")
            states+=1
    wheels=0
    for n in range(1,4):
        for k in range(1,4):
            for row in product(range(3),repeat=n+k):
                for c in (F(1,4),F(1,3),F(1,2),F(2,3),F(3,4)):
                    require(paper(row[:n],row[n:],c)==expand(row[:n],row[n:],c), f"wheel {row} {c}")
                    wheels+=1
    p_none_native,p_none_priority=F(3,4)**4,F(1,2)**4
    require((p_none_native,p_none_priority)==(F(81,256),F(1,16)), "coverage anchors")
    print("raw rarity bounds",*bounds(labels),"known-only",F(1,4))
    print("target/native",native,"balanced raw and reweighted",mixed)
    print("4 draws with zero rare",p_none_native,p_none_priority,"rare windows/sources",2,1)
    print("independent checks",states,wheels)
if __name__=="__main__":
    main()
