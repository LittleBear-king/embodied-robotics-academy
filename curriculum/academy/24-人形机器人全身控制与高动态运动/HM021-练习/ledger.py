from fractions import Fraction as F
from itertools import product

MASS = (2,3,5)
# Trajectories are supplied exact polynomials, each entry a coefficient triple.
POLY = ((0,1,1),(1,0,0),(-1,-1,1))
# (source, destination, scalar contribution); None labels the outside.
EDGES = ((None,0,1),(None,1,1),(None,2,12),
         (1,0,3),(2,1,2),(0,2,0))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def boundary(subset):
    require(bool(subset) and subset <= set(range(3)), "nonempty known subset")
    return sum(q*(int(v in subset)-int(u in subset)) for u,v,q in EDGES)


def center(t, subset):
    return sum(MASS[i]*(POLY[i][0]+POLY[i][1]*t+POLY[i][2]*t*t)
               for i in subset)/sum(MASS[i] for i in subset)


def main():
    count = 0
    for mask in product((False,True),repeat=3):
        selected = {i for i, used in enumerate(mask) if used}
        if not selected:
            continue
        m = sum(MASS[i] for i in selected)
        expected = sum(2*MASS[i]*POLY[i][2] for i in selected)
        require(boundary(selected) == expected, "edge ledger versus analytic acceleration")
        for t in (F(-1),F(0),F(1,2)):
            h = F(1,3)
            diff = (center(t+h,selected)-2*center(t,selected)+center(t-h,selected))/(h*h)
            require(m*diff == expected, "exact quadratic finite difference")
            count += 1
    whole = {0,1,2}
    require(boundary(whole) == 14 and boundary({0,1}) == 4, "subset oracles")
    require(center(F(0),whole) == F(-1,5), "initial oracle")
    require(boundary({1}) == 0 and boundary({2}) == 10, "signed crossing oracles")
    for bad in (set(), {3}):
        try:
            boundary(bad)
        except ValueError:
            continue
        raise RuntimeError("invalid subset accepted")
    print("boundary full:",boundary(whole))
    print("boundary A+B:",boundary({0,1}))
    print("exact center difference comparisons:",count)
    print("mass-weighted derivative, boundary signs, and subset checks: OK")


if __name__ == "__main__":
    main()
