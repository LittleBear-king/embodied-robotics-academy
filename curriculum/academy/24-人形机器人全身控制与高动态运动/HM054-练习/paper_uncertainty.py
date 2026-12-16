from fractions import Fraction as F
from itertools import product


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def dot(w,z):
    if len(w)!=len(z):
        raise ValueError("mismatched paper columns")
    return sum(a*b for a,b in zip(w,z))


def sign_box(w,box):
    if any(l>r for l,r in box):
        raise ValueError("invalid paper interval")
    pairs=tuple((a*l,a*r) for a,(l,r) in zip(w,box))
    return sum(map(min,pairs)),sum(map(max,pairs))


def all_corners(w,box):
    vals=tuple(dot(w,z) for z in product(*box))
    return min(vals),max(vals)


def budget_bounds(w,budget):
    if budget<0:
        raise ValueError("negative paper budget")
    v=max(map(abs,w))*budget
    return -v,v


def budget_grid(w,budget):
    grid=tuple(F(n,2) for n in range(-2,3))
    vals=tuple(dot(w,z) for z in product(grid,repeat=3) if sum(map(abs,z))<=budget)
    return min(vals),max(vals)


def base_interval(requirement,change):
    return requirement[0]-change[0],requirement[1]-change[1]


def main():
    w=(2,-3,1)
    unit=((-1,1),)*3
    nonsym=((-1,2),(-2,1),(0,1))
    check("known independent cube", sign_box(w,unit),(-6,6))
    check("known upper witness", 10+dot(w,(1,-1,1)),16)
    check("wrong all positive witness", 10+dot(w,(1,1,1)),10)
    check("known total edit budget",budget_bounds(w,1),(-3,3))
    check("one-coordinate budget witness",10+dot(w,(0,-1,0)),13)
    check("invalid witness for shared budget",sum(map(abs,(1,-1,1))),3)
    check("constant score shared same sign",tuple(10+dot(w,(u,u,u)) for u in (-1,0,1)),(10,10,10))
    check("shared sign-alternation extrema",tuple(10+dot(w,(u,-u,u)) for u in (-1,0,1)),(4,10,16))
    check("signed asymmetric endpoints",tuple(10+v for v in sign_box(w,nonsym)),(5,21))
    check("false symmetric lower",tuple(10+v for v in sign_box(w,((-2,2),(-2,2),(-1,1)))),(-1,21))
    check("cannot choose constant for range with wide changes",base_interval((8,14),(-6,6)),(14,8))
    check("unique constant for tight changes",base_interval((8,14),(-3,3)),(11,11))
    check("two separate highest values", (sign_box((1,1),unit[:2])[1],sign_box((-1,-1),unit[:2])[1]),
          (2,2))
    check("joint same-draft highest", sign_box((0,0),unit[:2])[1], 0)
    check("integer half-budget has only origin",tuple(z for z in product((-1,0,1),repeat=3)
                                                     if sum(map(abs,z))<=F(1,2)),((0,0,0),))
    box_seen=budget_seen=0
    boxes=(unit,nonsym,((F(-1,2),F(1,2)),(0,1),(F(-1,2),0)))
    for w in product(range(-2,3),repeat=3):
        for box in boxes:
            check("independent box corners",sign_box(w,box),all_corners(w,box))
            box_seen+=1
        for budget in (F(0),F(1,2),F(1)):
            check("independent allowed half-grid",budget_bounds(w,budget),budget_grid(w,budget))
            budget_seen+=1
    for f,args,msg in ((sign_box,((1,),((1,0),)),"invalid paper interval"),
                       (budget_bounds,((1,),-1),"negative paper budget")):
        try:
            f(*args)
        except ValueError as error:
            check("invalid paper-domain diagnostic",str(error),msg)
        else:
            raise ValueError("invalid paper input accepted")
    print("HM054 offline paper edit scores PASS")
    print(f"independent box comparisons={box_seen}; independent budget comparisons={budget_seen}")
    print("shared-variable, joint-score, asymmetric-box and fixed-base witnesses PASS")


if __name__=="__main__":
    main()
