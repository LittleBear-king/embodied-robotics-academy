"""Discrete paper-credit feasibility; no mechanics solver, robot, or engine."""
from fractions import Fraction as F
from itertools import product

POINTS = ((0, 0), (2, 0), (0, 2))
CASES = {
    "inside_balanced": ((1, 1), 0, "full_paper_witness"),
    "outside_triangle": ((2, 2), 0, "outside_projection"),
    "inside_reserve_fail": ((1, 1), 1, "joint_paper_constraints_fail"),
    "inner_with_reserve": ((F(1, 2), F(1, 2)), 1, "full_paper_witness"),
    "vertex_no_reserve": ((0, 0), 0, "full_paper_witness"),
}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def analytic(point, reserve):
    x, y = map(F, point)
    b, c = x/2, y/2
    a = 1-b-c
    if min(a, b, c) < 0:
        return "outside_projection"
    if F(reserve) > 2*a:
        return "joint_paper_constraints_fail"
    return "full_paper_witness"


def grid_audit(point, reserve):
    # Exhaustive only over this toy quarter-grid, not a generic feasibility solver.
    projection = False
    joint = False
    witnesses = 0
    for family in product(range(5), repeat=3):
        if sum(family) != 4:
            continue
        coefficients = tuple(F(i, 4) for i in family)
        resultant = tuple(sum(w*p[axis] for w,p in zip(coefficients,POINTS,strict=True))
                          for axis in range(2))
        if resultant != point:
            continue
        projection = True
        for tags in range(9):
            if tags == reserve and tags <= F(2*family[0],4):
                joint = True
                witnesses += 1
    tag = ("full_paper_witness" if joint else
           "joint_paper_constraints_fail" if projection else "outside_projection")
    return tag, witnesses


def main():
    for label, (point, reserve, expected) in CASES.items():
        direct = analytic(point, reserve)
        grid, n = grid_audit(point, reserve)
        require(direct == grid == expected, label)
        print(label, direct, "grid_witnesses="+str(n))
    tag,n = grid_audit((F(1,3),F(1,3)),0)
    require(tag == "outside_projection" and n == 0
            and analytic((F(1,3),F(1,3)),0) == "full_paper_witness", "grid blind spot")
    print("off_grid: analytic_yes grid_no inference=grid_not_continuous")


if __name__ == "__main__":
    main()
