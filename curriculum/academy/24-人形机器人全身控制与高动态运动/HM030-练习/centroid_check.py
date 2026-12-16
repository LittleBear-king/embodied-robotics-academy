from fractions import Fraction as F
from itertools import product

BASE = (("A",-2,2),("B",1,1),("C",4,3))


def need(ok,label):
    if not ok:
        raise ValueError(label)


def review(rows, witness=None):
    need(bool(rows), "nonempty ledger")
    ids = [name for name,_,_ in rows]
    need(len(ids)==len(set(ids)), "unique row identities")
    need(all(type(x) is int and type(w) is int and w > 0 for _,x,w in rows), "paper weight and coordinate types")
    w = sum(w for _,_,w in rows)
    center = F(sum(x*v for _,x,v in rows),w)
    if witness is not None:
        need(type(witness) is F and witness == center, "exact candidate")
    return center


def residual(rows, z):
    return sum(w*(x-z) for _,x,w in rows)


def main():
    z = review(BASE,F(3,2))
    need(residual(BASE,z)==0, "independent closure")
    need(residual(BASE,F(1)) == 3, "nonweighted mean witness")
    count = 0
    for coords in product(range(-2,3),repeat=3):
        group = tuple((name,x,w) for (name,_,w),x in zip(BASE,coords))
        c = review(group)
        need(residual(group,c)==0 and min(coords)<=c<=max(coords), "center and hull")
        moved = tuple((name,x+7,w) for name,x,w in group)
        need(review(moved)==c+7 and review(group[::-1])==c, "transformed cases")
        count += 1
    for g,z in (((),None),(BASE+BASE[:1],None),((("x",0,False),),None),(BASE,F(1))):
        try:
            review(g,z)
        except ValueError:
            continue
        raise RuntimeError("bad ledger silently accepted")
    print("fixed weighted center:",review(BASE))
    print("finite exact closure and transformation cases:",count)
    print("scope, duplicate, weight type, and wrong-center controls: OK")


if __name__ == "__main__":
    main()
