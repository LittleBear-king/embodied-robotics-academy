from fractions import Fraction as F
from itertools import product

BASE = (((0,1),(2,0)),((2,0),(-1,3)),((1,-1),(0,-1)))
ZERO = (((0,0),(0,1)),((2,0),(0,-1)))


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sub(r,o):
    return r[0]-o[0],r[1]-o[1]


def cross(r,p):
    return r[0]*p[1]-r[1]*p[0]


def directly(rows,o):
    return sum(cross(sub(r,o),p) for r,p in rows)


def collapsed(rows,o):
    px = sum(p[0] for _,p in rows)
    py = sum(p[1] for _,p in rows)
    base = sum(x*pyi for (x,_),(_,pyi) in rows)-sum(y*pxi for (_,y),(pxi,_) in rows)
    return base - o[0]*py + o[1]*px


def main():
    start,end=(0,0),(2,1)
    check(directly(BASE,start) == 3 and directly(BASE,end) == 0, "principal oracles")
    check(directly(BASE,(1,2)) == 3 and directly(ZERO,end) == -2, "parallel, zero-resultant oracles")
    check(directly(BASE,(0,3)) == 6, "wrong-sign control")
    n = 0
    for data in (BASE,ZERO):
        for origin in product((F(-1),F(0),F(1,2),F(1)),repeat=2):
            expected = collapsed(data,origin)
            check(directly(data,origin) == expected, "term-wise versus collapsed")
            check(directly(data[::-1],origin) == expected, "order")
            h = (F(2,3),F(-1,2))
            moved = tuple((((r[0]+h[0]),(r[1]+h[1])),p) for r,p in data)
            check(directly(moved,(origin[0]+h[0],origin[1]+h[1])) == expected, "joint shift")
            n += 1
    doubled = BASE + BASE
    check(directly(doubled,start) == 6, "duplicate records change totals")
    print("base origin and shifted reference:", directly(BASE,start), directly(BASE,end))
    print("zero resultant, nonzero moment:",directly(ZERO,end))
    print("independent reference comparisons:", n)
    print("parallel, orientation, reordering, joint shift, duplicates: OK")


if __name__ == "__main__":
    main()
