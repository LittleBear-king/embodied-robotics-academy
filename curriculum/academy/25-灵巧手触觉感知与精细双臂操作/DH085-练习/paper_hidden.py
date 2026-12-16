"""DH085: exact filtering of fictional ink cards, no devices."""
from fractions import Fraction as F
from itertools import product


HALF = F(1,2)
QUARTER = F(1,4)
MODEL = (F(3,4),QUARTER)


def check(ok, why):
    if not ok:
        raise ValueError(why)


def validate(seq,r,b,p):
    check(0<=r<=1 and 0<=b<=1 and all(0<=x<=1 for x in p), "probability bounds")
    check(all(o is None or (type(o) is int and o in (0,1)) for o in seq),"bad symbol")


def filtering(seq,r,b,p):
    validate(seq,r,b,p)
    cum = F(1)
    rows = []
    for y in seq:
        pred = b*p[0]+(1-b)*p[1]
        if y is None:
            obs_hi, obs_lo = F(1),F(1)
        elif y == 1:
            obs_hi,obs_lo = p
        else:
            obs_hi,obs_lo = 1-p[0],1-p[1]
        factor = b*obs_hi+(1-b)*obs_lo
        cum *= factor
        if not factor:
            rows.append((b,pred,factor,None,cum))
            break
        posterior = b*obs_hi/factor
        rows.append((b,pred,factor,posterior,cum))
        b = posterior*(1-r)+(1-posterior)*r
    return rows


def path_mass(seq,r,b,p):
    # Path orientation: 0 denotes H, 1 denotes L.
    if not seq:
        return F(1), b
    total = high = F(0)
    for path in product((0,1),repeat=len(seq)):
        weight = b if path[0] == 0 else 1-b
        for left,right in zip(path,path[1:]):
            weight *= (1-r) if left == right else r
        for z,value in zip(path,seq):
            if value is not None:
                weight *= p[z] if value == 1 else 1-p[z]
        total += weight
        if path[-1] == 0:
            high += weight
    return total,high


def enumerable(seq,r,b,p):
    rows = []
    for i,y in enumerate(seq):
        m,prior_top = path_mass(seq[:i]+(None,),r,b,p)
        check(m>0,"continued after impossible prefix")
        pred_mass,_ = path_mass(seq[:i]+(1,),r,b,p)
        total,top = path_mass(seq[:i+1],r,b,p)
        rows.append((prior_top/m,pred_mass/m,total/m,top/total if total else None,total))
        if not total:
            break
    return rows


def compare(seq,r,b=HALF,p=MODEL):
    a, z = filtering(seq,r,b,p),enumerable(seq,r,b,p)
    check(a==z,"forward filter and whole hidden paths differ")
    return a


def main():
    a = compare((1,None,1),QUARTER)
    check([rec[3] for rec in a]==[F(3,4),F(5,8),F(27,34)]
          and a[-1][1]==F(17,32) and a[-1][-1]==F(17,64),"worked prefix")
    check(compare((1,1),QUARTER)[-1][-1] == F(9,32), "dropping page changes likelihood")
    check(compare((1,0,1),QUARTER)[-1] != a[-1], "reading hidden page as zero")
    probs = [compare((1,1),r)[-1][-1] for r in (F(0),HALF,F(1))]
    check(probs == [F(5,16),F(1,4),F(3,16)],"equal margins, distinct pairs")
    mass0,massh,mass1 = [path_mass((1,1,1),r,HALF,MODEL)[0] for r in (F(0),HALF,F(1))]
    check(HALF*(mass0+mass1)==F(5,32) and massh==F(1,8),"persistent mixture versus iid")
    for labels in product((0,1),repeat=3):
        extended = (labels[0],None,labels[1],None,labels[2])
        check(path_mass(extended,QUARTER,HALF,MODEL)[0] ==
              path_mass(extended,1-QUARTER,HALF,MODEL)[0],"even gaps")
    check(compare((0,),F(0),F(1),(F(1),F(0))) == [(F(1),F(1),F(0),None,F(0))],
          "impossible evidence")
    check(compare((None,),F(0),F(1),(F(1),F(0))) == [(F(1),F(1),F(1),F(1),F(1))],
          "missing does not imply impossible")
    p1 = compare((1,),QUARTER)[0]
    check(compare((1,0,1),QUARTER)[0] == compare((1,1,0),QUARTER)[0] == p1,
          "no future labels in filter")
    all_paths = [(i,None,j) for i,j in product((0,1),repeat=2)]
    check(sum(path_mass(s,QUARTER,HALF,MODEL)[0] for s in all_paths)==F(1),
          "conditional evidence normalization")

    cases = conflicts = 0
    for n in range(5):
        for seq in product((None,0,1),repeat=n):
            for r,b,p in product((F(0),QUARTER,HALF,1-QUARTER,F(1)),
                                  (F(0),HALF,F(1)),(MODEL,(F(1),F(0)))):
                out = compare(seq,r,b,p)
                cases += 1
                conflicts += bool(out and out[-1][-1]==0)
    print(f"paper-only cases={cases} impossible_prefixes={conflicts} named=10")
    print("worked_likelihood=17/64 fixed-mixture=5/32 re-draw=1/8")


if __name__ == "__main__":
    main()
